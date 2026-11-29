"""Security, CORS, idempotency, concurrency, and repository secret-hygiene tests."""
from __future__ import annotations

import re
from pathlib import Path
from fastapi.testclient import TestClient

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.eval_runner import run_golden_eval_suite
from backend.agents.orchestrator import PulsoOrchestrator
from backend.domain.emvco_parser import crc16_ccitt, parse_emvco_qr
from backend.main import ROOT_DIR, app


def _tlv(tag: str, val: str) -> str:
    return f"{tag}{len(val.encode('utf-8')):02d}{val}"


def test_dynamic_pix_url_and_keyless_whitelist_isolation(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "sec_qr.db"))
    client = TestClient(app)

    mai_dyn = _tlv("00", "br.gov.bcb.pix") + _tlv("25", "qr.pix.example.com/v2/9f8e7d")
    body_dyn = (
        _tlv("00", "01") + _tlv("26", mai_dyn) + _tlv("52", "0000") + _tlv("53", "986")
        + _tlv("54", "500.00") + _tlv("58", "BR") + _tlv("59", "Quiosque Praia")
        + _tlv("60", "RIO") + "6304"
    )
    dyn_qr = body_dyn + crc16_ccitt(body_dyn)
    parsed_dyn = parse_emvco_qr(dyn_qr)
    assert parsed_dyn.crc_valid is True and parsed_dyn.pix_key == "qr.pix.example.com/v2/9f8e7d"

    r_dyn = client.post("/api/pulso/evaluate", json={
        "qr_payload": dyn_qr, "recipient_label": "Café Cultura Floripa",
        "recipient_key": "12345678000195", "declared_amount": "500.00",
        "currency": "BRL", "idempotency_key": "sec_dyn_qr_01",
    })
    assert r_dyn.status_code == 200 and r_dyn.json()["friction"] == "AMBAR"
    assert "new_pix_merchant_verify_identity" in r_dyn.json()["rules_triggered"]

    body_keyless = (
        _tlv("00", "01") + _tlv("26", _tlv("00", "br.gov.bcb.pix")) + _tlv("52", "0000")
        + _tlv("53", "986") + _tlv("54", "30.00") + _tlv("58", "BR")
        + _tlv("59", "Vendedor") + _tlv("60", "SP") + "6304"
    )
    r_keyless = client.post("/api/pulso/evaluate", json={
        "qr_payload": body_keyless + crc16_ccitt(body_keyless),
        "recipient_label": "Café Cultura Floripa", "recipient_key": "12345678000195",
        "declared_amount": "30.00", "currency": "BRL", "idempotency_key": "sec_keyless_qr_01",
    })
    assert r_keyless.status_code == 200 and r_keyless.json()["friction"] == "AMBAR"
    assert "missing_recipient_key_verify_identity" in r_keyless.json()["rules_triggered"]

    r_manual = client.post("/api/pulso/evaluate", json={
        "qr_payload": "", "recipient_label": "Persona sin llave", "recipient_key": "",
        "declared_amount": "20.00", "currency": "USD", "idempotency_key": "sec_manual_nokey_01",
    })
    assert r_manual.status_code == 200 and r_manual.json()["friction"] == "AMBAR"
    assert "missing_recipient_key_verify_identity" in r_manual.json()["rules_triggered"]


def test_cors_preflight_allows_render_and_cloud_run_and_blocks_untrusted() -> None:
    client = TestClient(app)
    for origin in ("https://belo-pulso-mesa.onrender.com", "https://belo-pulso-mesa-uc.a.run.app"):
        ok = client.options("/api/pulso/evaluate", headers={
            "Origin": origin, "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type,X-Belo-Session-Tag",
        })
        assert ok.status_code == 200 and ok.headers.get("access-control-allow-origin") == origin

    bad = client.options("/api/pulso/evaluate", headers={
        "Origin": "https://evil-phishing.example.com", "Access-Control-Request-Method": "POST",
    })
    assert bad.status_code == 400


def test_approve_tx_idempotent_replay_returns_message_es(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "sec_replay.db"))
    client = TestClient(app)

    ev = client.post("/api/pulso/evaluate", json={
        "recipient_label": "$mama.medellin", "recipient_key": "$mama.medellin",
        "declared_amount": "12.00", "currency": "USD", "idempotency_key": "sec_approve_replay_01",
    }).json()
    first = client.post("/api/tx/approve", json={"tx_id": ev["tx_id"], "idempotency_key": "sec_approve_replay_01"})
    assert first.status_code == 200 and first.json()["idempotent_replay"] is False
    assert isinstance(first.json()["message_es"], str) and first.json()["message_es"]

    replay = client.post("/api/tx/approve", json={"tx_id": ev["tx_id"], "idempotency_key": "sec_approve_replay_01"})
    assert replay.status_code == 200 and replay.json()["idempotent_replay"] is True
    assert "idempotencia" in replay.json()["message_es"].lower()


def test_mesa_split_concurrent_wallet_drain_graceful_zero_transfer(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "sec_split_race.db"))

    def drained_transfer(*args, **kwargs):
        raise ValueError("Saldo insuficiente en billetera principal por retiro concurrente.")

    monkeypatch.setattr(LedgerSqliteAdapter, "transfer_pocket", drained_transfer)
    client = TestClient(app)
    resp = client.post("/api/mesa/split", json={
        "title": "Cena Concurrente", "total_amount": "100.00", "bill_currency": "USD",
        "auto_retain_pct": "25", "idempotency_key": "sec_split_race_01",
        "participants": [
            {"name": "Santi", "belotag": "$santi.latam", "country": "BR", "currency": "BRL"},
            {"name": "Laura", "belotag": "$laura.bogota", "country": "CO", "currency": "COP"},
        ],
    })
    assert resp.status_code == 200 and resp.json()["actual_transferred_usdt"] == "0.00"
    assert resp.json()["split"]["anti_pasamanos"]["actual_transferred_usdt"] == "0.00"


def test_golden_eval_e09_idempotency_enforces_allow_live_llm_false(tmp_path: Path, monkeypatch) -> None:
    seen_flags: list[bool] = []
    orig_eval = PulsoOrchestrator.evaluate_payment

    def spy_eval(self, req, user_tag, allow_live_llm: bool = True):
        seen_flags.append(allow_live_llm)
        return orig_eval(self, req, user_tag, allow_live_llm=allow_live_llm)

    monkeypatch.setattr(PulsoOrchestrator, "evaluate_payment", spy_eval)
    report = run_golden_eval_suite(LedgerSqliteAdapter(db_path=tmp_path / "spy_eval.db"), SyntheticFeedAdapter())
    assert report["all_passed"] is True and len(seen_flags) >= 8 and all(f is False for f in seen_flags)


def test_repository_files_contain_zero_hardcoded_api_keys() -> None:
    pat = re.compile(
        r"AIza[0-9A-Za-z\-_]{20,}|sk-or-v1-[0-9A-Za-z\-_]{20,}|"
        r"(GEMINI_API_KEY|OPENROUTER_API_KEY)[ \t]*=[ \t]*(?!tu_|your_|<|\$\{)\S+"
    )
    assert pat.search("sk-or-" + "v1-" + "a" * 32)
    assert pat.search("OPENROUTER_API_KEY" + "=" + "sk-live-secret")
    skip_dirs = {".venv", "node_modules", ".git", "dist", "__pycache__", ".pytest_cache", ".cache"}
    for path in ROOT_DIR.rglob("*"):
        if not path.is_file() or any(part in skip_dirs for part in path.parts):
            continue
        if path.suffix.lower() in {".png", ".ico", ".pyc", ".db"}:
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert not pat.search(text), f"Potential secret found in {path.relative_to(ROOT_DIR)}"
