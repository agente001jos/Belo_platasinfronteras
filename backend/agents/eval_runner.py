"""Live runner for the 10-case Golden Dataset (E01-E10)."""
from __future__ import annotations

import uuid
from decimal import Decimal

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.orchestrator import PulsoOrchestrator
from backend.domain.emvco_parser import build_emvco_pix_payload
from backend.domain.fx_treasury import compute_mesa_split
from backend.domain.models import (
    PulsoEvaluateRequest,
    SplitBillRequest,
    SplitParticipant,
    TxState,
)


def _qr_for_mode(mode: str) -> str:
    if mode == "valid_cafe":
        return build_emvco_pix_payload(
            pix_key="12345678000195",
            merchant_name="Cafe Cultura Floripa",
            merchant_city="FLORIANOPOLIS",
            amount=Decimal("42.50"),
            txid="CAFEFLN01",
        )
    if mode == "tampered_x10":
        return build_emvco_pix_payload(
            pix_key="99988877766",
            merchant_name="Tienda Playa",
            merchant_city="FLORIANOPOLIS",
            amount=Decimal("420.00"),
            txid="SCAM999",
            tamper_crc=True,
        )
    if mode == "valid_hotel_b":
        return build_emvco_pix_payload(
            pix_key="55443322000188",
            merchant_name="HOTEL POUSADA BUZIOS",
            merchant_city="BUZIOS",
            amount=Decimal("680.00"),
            txid="HTLBUZIOSB",
        )
    return ""


def run_golden_eval_suite(
    ledger: LedgerSqliteAdapter,
    feed: SyntheticFeedAdapter,
    user_tag: str = "$santi.latam",
) -> dict:
    """Execute all 10 Golden Dataset cases live and return a structured audit report."""
    orch = PulsoOrchestrator(ledger, feed)
    cases = feed.load_golden_evals()
    results: list[dict] = []
    run_salt = uuid.uuid4().hex[:6]

    for case in cases:
        cid = case["id"]
        kind = case["kind"]
        passed = False
        detail = ""
        trace_id = ""

        if kind == "pulso":
            inp = case["input"]
            req = PulsoEvaluateRequest(
                qr_payload=_qr_for_mode(inp.get("qr_mode", "none")),
                recipient_label=inp["recipient_label"],
                recipient_key=inp["recipient_key"],
                declared_amount=Decimal(inp["declared_amount"]),
                currency=inp["currency"],
                source_pocket=inp["source_pocket"],
                active_unknown_call=inp["active_unknown_call"],
                chat_context=inp.get("chat_context", ""),
                merchant_ref=inp.get("merchant_ref", ""),
                idempotency_key=f"eval_{cid}_{run_salt}",
            )
            ver = orch.evaluate_payment(req, user_tag, allow_live_llm=False)
            trace_id = ver.trace_id
            expected_rules = case.get("expected_rule_contains", [])
            rules_ok = all(r in ver.rules_triggered for r in expected_rules)
            passed = ver.friction.value == case["expected_friction"] and rules_ok
            detail = f"friction={ver.friction.value}, tier1={ver.tier1_ms}ms, rules={ver.rules_triggered}"

        elif kind == "mesa_split":
            inp = case["input"]
            req = SplitBillRequest(
                title=inp["title"],
                total_amount=Decimal(inp["total_amount"]),
                bill_currency=inp["bill_currency"],
                auto_retain_pct=Decimal(inp["auto_retain_pct"]),
                idempotency_key=f"eval_{cid}_{run_salt}",
                participants=[
                    SplitParticipant(name="Santi", belotag="$santi.latam", country="BR", currency="BRL"),
                    SplitParticipant(name="Laura", belotag="$laura.bogota", country="CO", currency="COP"),
                    SplitParticipant(name="Mateo", belotag="$mateo.ba", country="AR", currency="ARS"),
                    SplitParticipant(name="Valeria", belotag="$vale.cdmx", country="MX", currency="MXN"),
                ],
            )
            split = compute_mesa_split(req)
            passed = split["rounding_error_usd"] == case["expected_rounding_error_usd"]
            detail = f"total_usd={split['total_usd']}, error={split['rounding_error_usd']}, retained={split['anti_pasamanos']['retained_usdt']} USDT"

        elif kind == "epam_timeout":
            req = PulsoEvaluateRequest(
                qr_payload=_qr_for_mode("valid_cafe"),
                recipient_label="Café Cultura Floripa",
                recipient_key="12345678000195",
                declared_amount=Decimal("42.50"),
                currency="BRL",
                idempotency_key=f"eval_{cid}_{run_salt}",
            )
            ver = orch.evaluate_payment(req, user_tag, allow_live_llm=False)
            trace_id = ver.trace_id
            t_unk = ledger.transition_tx(ver.tx_id, TxState.DESCONOCIDA, "network_timeout_eval")
            t_ok = ledger.transition_tx(ver.tx_id, TxState.CONFIRMADA, "reconciled_confirmed_eval")
            passed = (
                t_unk["state"] == case["expected_intermediate_state"]
                and t_ok["state"] == case["expected_final_state"]
            )
            detail = f"states: pendiente -> {t_unk['state']} -> {t_ok['state']}"

        elif kind == "idempotency":
            idem = f"eval_{cid}_{run_salt}"
            req = PulsoEvaluateRequest(
                recipient_label="$mama.medellin",
                recipient_key="$mama.medellin",
                declared_amount=Decimal("25.00"),
                currency="USD",
                idempotency_key=idem,
            )
            v1 = orch.evaluate_payment(req, user_tag, allow_live_llm=False)
            v2 = orch.evaluate_payment(req, user_tag, allow_live_llm=False)
            trace_id = v1.trace_id
            passed = v1.tx_id == v2.tx_id and v1.trace_id == v2.trace_id
            detail = f"tx_id_1={v1.tx_id} == tx_id_2={v2.tx_id}"

        elif kind == "direct_read":
            ov = orch.direct_balance_overview(user_tag)
            trace_id = ov["trace_id"]
            passed = ov["agents_invoked"] == case["expected_agents_invoked"]
            detail = f"agents_invoked={ov['agents_invoked']}, latency={ov['latency_ms']}ms"

        results.append(
            {
                "id": cid,
                "category": case["category"],
                "name": case["name"],
                "passed": passed,
                "trace_id": trace_id,
                "detail": detail,
            }
        )

    total = len(results)
    passed_count = sum(1 for r in results if r["passed"])
    return {
        "passed": passed_count,
        "total": total,
        "pass_rate_pct": round((passed_count / total) * 100, 1) if total else 0.0,
        "all_passed": passed_count == total,
        "results": results,
    }
