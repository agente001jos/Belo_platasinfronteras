"""Unit & API tests for surgical rectification optimizations."""
from __future__ import annotations

from decimal import Decimal
from pathlib import Path
import httpx
from fastapi.testclient import TestClient

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.eval_runner import run_golden_eval_suite
from backend.domain.corridors import CorridorQuoteRequest, list_corridors, quote_corridor
from backend.main import app


def test_corridors_decimal_math_and_api_endpoints(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "corridor_ledger.db"))
    corridors = list_corridors()
    assert len(corridors) == 4
    assert {c["corridor_id"] for c in corridors} == {
        "US_CO_CASHAPP",
        "AR_BR_PIX",
        "US_VE_PE_LINK",
        "CO_MX_TWIN",
    }

    q_co = quote_corridor(CorridorQuoteRequest(corridor_id="US_CO_CASHAPP", amount_usd=Decimal("200.00")))
    assert q_co["belo_fee_usd"] == "0.00"
    assert q_co["traditional_loss_usd"] == "9.92"
    assert q_co["net_saved_usd"] == "9.92"
    assert q_co["belo_local_amount"] == "876000.00"
    assert q_co["annual_yield_if_saved_usdt"] == "20.00"

    q_br = quote_corridor(
        CorridorQuoteRequest(corridor_id="AR_BR_PIX", amount_usd=Decimal("100.00"), save_in_usdt_apy=False)
    )
    assert q_br["traditional_loss_usd"] == "6.80"
    assert q_br["annual_yield_if_saved_usdt"] == "0.00"

    client = TestClient(app)
    r_list = client.get("/api/mesa/corridors")
    assert r_list.status_code == 200
    assert len(r_list.json()["corridors"]) == 4

    r_quote = client.post(
        "/api/mesa/corridor-quote",
        json={"corridor_id": "US_VE_PE_LINK", "amount_usd": "200.00", "save_in_usdt_apy": True},
    )
    assert r_quote.status_code == 200
    assert r_quote.json()["traditional_loss_usd"] == "12.72"
    assert r_quote.json()["belo_local_amount"] == "200.00"

    for bad_amt in ("NaN", "-5.00", "abc"):
        bad = client.post("/api/mesa/corridor-quote", json={"corridor_id": "US_CO_CASHAPP", "amount_usd": bad_amt})
        assert bad.status_code == 422


def test_eval_suite_skips_live_llm_even_with_openrouter_key(tmp_path: Path, monkeypatch) -> None:
    def boom(*args, **kwargs):
        raise AssertionError("run_golden_eval_suite must never make live HTTP calls")

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-live-should-be-bypassed")
    monkeypatch.setattr(httpx, "Client", boom)

    ledger = LedgerSqliteAdapter(db_path=tmp_path / "eval_fast.db")
    feed = SyntheticFeedAdapter()
    report = run_golden_eval_suite(ledger=ledger, feed=feed)
    assert report["all_passed"] is True
    assert report["passed"] == 10


def test_mesa_split_actual_transferred_and_pix_timeout_copy(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "mesa_honest.db"))
    client = TestClient(app)

    # Move $1370.50 from wallet_main to usdt_yield_10 so only $50.00 remains in wallet_main (default is $1420.50)
    dep = client.post(
        "/api/mesa/pocket",
        json={"pocket_id": "usdt_yield_10", "amount_usdt": "1370.50", "direction": "deposit", "idempotency_key": "drain_1370_01"},
    )
    assert dep.status_code == 200

    # Split $400 USD with 50% retention -> retained_usdt = 200.00, but only 50.00 in wallet_main!
    sp = client.post(
        "/api/mesa/split",
        json={
            "title": "Prueba Saldo Parcial",
            "total_amount": "400.00",
            "bill_currency": "USD",
            "auto_retain_pct": "50",
            "idempotency_key": "split_partial_01",
            "participants": [
                {"name": "Santi", "belotag": "$santi.latam", "country": "BR", "currency": "BRL"},
                {"name": "Laura", "belotag": "$laura.bogota", "country": "CO", "currency": "COP"},
            ],
        },
    )
    assert sp.status_code == 200
    body = sp.json()
    assert body["split"]["anti_pasamanos"]["retained_usdt"] == "200.00"
    assert body["actual_transferred_usdt"] == "50.00"
    assert body["split"]["anti_pasamanos"]["actual_transferred_usdt"] == "50.00"

    # Traveler-facing Pix cashier timeout copy for EPAM desconocida
    ev = client.post(
        "/api/pulso/evaluate",
        json={
            "recipient_label": "$mama.medellin",
            "recipient_key": "$mama.medellin",
            "declared_amount": "15.00",
            "currency": "USD",
            "idempotency_key": "pix_timeout_copy_01",
        },
    ).json()
    timeout_res = client.post(
        "/api/tx/approve",
        json={"tx_id": ev["tx_id"], "idempotency_key": "pix_timeout_copy_01", "simulate_network_timeout": True},
    )
    assert timeout_res.status_code == 200
    assert timeout_res.json()["tx"]["state"] == "desconocida"
    assert "NO vuelvas a escanear" in timeout_res.json()["message_es"]
