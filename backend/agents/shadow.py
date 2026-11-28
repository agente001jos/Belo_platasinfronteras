"""EXOPHOS Shadow: passive critical auditor catching #B preauth & injection."""
from __future__ import annotations

from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.domain.fraud_rules import Tier1Assessment
from backend.domain.fx_treasury import quantize_money
from backend.domain.models import (
    Evidencias,
    FrictionLevel,
    PulsoEvaluateRequest,
    ReporteShadow,
)


def run_shadow(
    trace_id: str,
    req: PulsoEvaluateRequest,
    tier1: Tier1Assessment,
    evidencias: Evidencias,
    feed: SyntheticFeedAdapter,
) -> ReporteShadow:
    """Critically verify ledger anomalies (#B preauth), coercion, and injection."""
    alerts: list[str] = []
    coercion_score = 0
    preauth_conflict = False
    injection_blocked = False
    rec = FrictionLevel.VERDE

    merchant_hint = (
        req.merchant_ref
        or tier1.resolved_recipient_name
        or req.recipient_label
    )
    amt_str = str(quantize_money(req.declared_amount))
    prior_preauth = feed.find_released_preauth(merchant_hint, amt_str, currency=req.currency)
    if prior_preauth is not None:
        preauth_conflict = True
        alerts.append("shadow_preauth_b_duplicate")
        coercion_score += 55
        rec = FrictionLevel.ROJO

    if evidencias.prompt_injection_detected:
        injection_blocked = True
        alerts.append("shadow_prompt_injection_blocked")
        coercion_score += 80
        rec = FrictionLevel.ROJO

    if evidencias.suspected_scam_phrases:
        coercion_score += 35 + 15 * len(evidencias.suspected_scam_phrases)
        alerts.append("shadow_social_engineering_detected")
        if req.active_unknown_call or "yield_pocket_high_drain" in tier1.rules_triggered:
            rec = FrictionLevel.ROJO
        elif rec != FrictionLevel.ROJO:
            rec = FrictionLevel.AMBAR

    if req.active_unknown_call and not tier1.is_whitelisted_contact:
        coercion_score += 30
        if rec == FrictionLevel.VERDE:
            rec = FrictionLevel.AMBAR

    coercion_score = min(100, coercion_score)

    if preauth_conflict and prior_preauth:
        note = (
            f"Shadow detectó preautorización liberada ({prior_preauth['tag']}) en "
            f"{prior_preauth['counterparty']} por {prior_preauth['currency']} {prior_preauth['amount_local']}. "
            "Evitamos un doble cobro."
        )
    elif injection_blocked:
        note = (
            "Shadow bloqueó un intento de Prompt Injection oculto en la nota/chat. "
            "El Juez determinista mantiene el control absoluto de montos y reglas."
        )
    elif alerts:
        note = (
            f"Shadow elevó alerta por ingeniería social (score {coercion_score}/100): "
            + ", ".join(evidencias.suspected_scam_phrases[:3])
        )
    else:
        note = "Shadow auditó historial, preautorizaciones #B y contexto sin hallar anomalías."

    return ReporteShadow(
        trace_id=trace_id,
        alerts=alerts,
        preauth_b_conflict=preauth_conflict,
        coercion_score=coercion_score,
        prompt_injection_blocked=injection_blocked,
        shadow_recommendation=rec,
        audit_note_es=note,
    )
