"""Single-process EXOPHOS Orchestrator (0 A2A, TRACE ID, direct-read fast path)."""
from __future__ import annotations

import json
import time
import uuid
from decimal import Decimal

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.explorer import run_explorer
from backend.agents.judge import run_judge
from backend.agents.shadow import run_shadow
from backend.domain.fraud_rules import evaluate_tier1_rules
from backend.domain.fx_treasury import to_usd, traditional_savings_usd
from backend.domain.models import (
    FrictionLevel,
    PlanMision,
    PulsoEvaluateRequest,
    TxState,
    Veredicto,
)


def new_trace_id() -> str:
    return f"trc_{uuid.uuid4().hex[:12]}"


def new_tx_id() -> str:
    return f"tx_{uuid.uuid4().hex[:10]}"


class PulsoOrchestrator:
    """In-process EXOPHOS pipeline connecting Tier 1 deterministic guard + Shadow."""

    def __init__(self, ledger: LedgerSqliteAdapter, feed: SyntheticFeedAdapter) -> None:
        self.ledger = ledger
        self.feed = feed

    def direct_balance_overview(self, user_tag: str) -> dict:
        """Apply 'A veces la mejor granja es ninguna': zero LLM/agent calls on reads."""
        t0 = time.perf_counter()
        trace_id = new_trace_id()
        pockets = self.ledger.get_pockets()
        total_usdt = sum((Decimal(p["balance"]) for p in pockets), Decimal("0.00"))
        yield_usdt = sum(
            (Decimal(p["balance"]) for p in pockets if Decimal(p["apy_pct"]) > 0),
            Decimal("0.00"),
        )
        profile = self.feed.load_feed()["user_profile"]
        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        plan = PlanMision(
            trace_id=trace_id,
            mission_type="direct_read",
            requires_agents=False,
            steps=["sqlite_read_pockets", "compute_decimal_totals"],
            budget_limit_usd=Decimal("0.00"),
        )
        return {
            "trace_id": trace_id,
            "user_tag": user_tag,
            "profile": profile,
            "pockets": pockets,
            "total_balance_usdt": str(total_usdt),
            "yielding_balance_usdt": str(yield_usdt),
            "projected_annual_yield_usdt": str((yield_usdt * Decimal("0.10")).quantize(Decimal("0.01"))),
            "agents_invoked": [],
            "latency_ms": elapsed,
            "plan": plan.model_dump(mode="json"),
            "trusted_contacts": self.feed.get_trusted_contacts(),
            "recent_synthetic_txs": self.feed.get_transactions(),
            "recent_ledger_txs": self.ledger.recent_transactions(10),
        }

    def evaluate_payment(
        self, req: PulsoEvaluateRequest, user_tag: str, allow_live_llm: bool = True
    ) -> Veredicto:
        """Two-speed pre-signature shield with atomic idempotency and SQLite Outbox."""
        existing = self.ledger.get_by_idempotency(req.idempotency_key)
        if existing:
            cached = json.loads(existing["payload_json"])
            cached["tx_state"] = existing["state"]
            return Veredicto.model_validate(cached)

        t_start = time.perf_counter()
        trace_id = new_trace_id()
        tx_id = new_tx_id()
        amount_usd = to_usd(req.declared_amount, req.currency)
        saved_usd = traditional_savings_usd(amount_usd)
        yield_bal = self.ledger.get_pocket_balance("usdt_yield_10")

        tier1 = evaluate_tier1_rules(
            req=req,
            trusted_contacts=self.feed.get_trusted_contacts(),
            yield_balance_usdt=yield_bal,
            amount_usd=amount_usd,
        )
        tier1_ms = (time.perf_counter() - t_start) * 1000

        needs_tier2 = (
            not tier1.is_whitelisted_contact
            or bool(req.chat_context.strip())
            or bool(req.note.strip())
            or bool(req.merchant_ref.strip())
            or tier1.friction != FrictionLevel.VERDE
        )
        agents_invoked: list[str] = ["tier1_deterministic"]
        steps = ["tier1_emvco_and_rules"]
        evidencias = None
        shadow = None

        if needs_tier2:
            steps.extend(["explorer_context_audit", "shadow_critical_audit", "judge_deterministic_gate"])
            evidencias = run_explorer(trace_id, req, allow_live_llm=allow_live_llm)
            agents_invoked.append(f"explorer:{evidencias.mode}")
            shadow = run_shadow(trace_id, req, tier1, evidencias, self.feed)
            agents_invoked.append("shadow_auditor")
        else:
            steps.append("judge_deterministic_gate")

        agents_invoked.append("judge_deterministic")
        plan = PlanMision(
            trace_id=trace_id,
            mission_type="pulso_guard",
            requires_agents=needs_tier2,
            steps=steps,
        )
        cosigner = self.feed.load_feed()["user_profile"]["trusted_cosigner"]
        cosigner_label = f"{cosigner['name']} ({cosigner['belotag']})"
        total_ms = (time.perf_counter() - t_start) * 1000

        veredicto = run_judge(
            trace_id=trace_id,
            tx_id=tx_id,
            idempotency_key=req.idempotency_key,
            tier1=tier1,
            plan=plan,
            evidencias=evidencias,
            shadow=shadow,
            tier1_ms=tier1_ms,
            total_ms=total_ms,
            agents_invoked=agents_invoked,
            amount_usd=amount_usd,
            saved_usd=saved_usd,
            trusted_cosigner_label=cosigner_label,
        )

        row, is_dup = self.ledger.create_or_get_tx(
            tx_id=tx_id,
            idempotency_key=req.idempotency_key,
            trace_id=trace_id,
            user_tag=user_tag,
            kind="pulso_payment",
            recipient=tier1.resolved_recipient_name,
            currency=req.currency,
            amount_local=req.declared_amount,
            amount_usd=amount_usd,
            source_pocket=req.source_pocket,
            friction=veredicto.friction.value,
            initial_state=TxState.PENDIENTE,
            payload=veredicto.model_dump(mode="json"),
        )
        if is_dup:
            cached = json.loads(row["payload_json"])
            cached["tx_state"] = row["state"]
            return Veredicto.model_validate(cached)
        return veredicto
