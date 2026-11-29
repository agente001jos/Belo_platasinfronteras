"""Integration tests: FastAPI endpoints, Shadow #B/injection, and 10/10 Golden Evals."""
from pathlib import Path
from fastapi.testclient import TestClient

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.eval_runner import run_golden_eval_suite
from backend.main import app


def test_golden_eval_suite_passes_10_of_10(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    ledger = LedgerSqliteAdapter(db_path=tmp_path / "eval_ledger.db")
    feed = SyntheticFeedAdapter()
    report = run_golden_eval_suite(ledger=ledger, feed=feed)
    assert report["total"] == 10
    assert report["passed"] == 10, f"Failed cases: {[r for r in report['results'] if not r['passed']]}"
    assert report["all_passed"] is True


def test_api_end_to_end_pulso_mesa_and_audit(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "api_ledger.db"))
    client = TestClient(app)

    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    ov = client.get("/api/overview")
    assert ov.status_code == 200
    assert ov.json()["agents_invoked"] == []
    assert len(ov.json()["pockets"]) == 3

    presets = client.get("/api/pulso/presets").json()["presets"]
    hotel = next(p for p in presets if p["id"] == "hotel_preauth_b_rojo")
    ev = client.post(
        "/api/pulso/evaluate",
        json={
            "qr_payload": hotel["qr_payload"],
            "recipient_label": hotel["recipient_label"],
            "recipient_key": hotel["recipient_key"],
            "declared_amount": hotel["declared_amount"],
            "currency": hotel["currency"],
            "source_pocket": hotel["source_pocket"],
            "active_unknown_call": False,
            "chat_context": hotel["chat_context"],
            "merchant_ref": hotel["merchant_ref"],
            "idempotency_key": "api_e2e_hotel_b_01",
        },
    )
    assert ev.status_code == 200
    body = ev.json()
    assert body["friction"] == "ROJO"
    assert "shadow_preauth_b_duplicate" in body["rules_triggered"]

    # Approving ROJO without trusted co-signer code must be blocked (403)
    blocked = client.post(
        "/api/tx/approve",
        json={"tx_id": body["tx_id"], "idempotency_key": "api_e2e_hotel_b_01", "trusted_cosign_code": "WRONG"},
    )
    assert blocked.status_code == 403

    # Run 10/10 Golden Dataset via HTTP endpoint
    eval_resp = client.post("/api/evals/run")
    assert eval_resp.status_code == 200
    assert eval_resp.json()["all_passed"] is True
