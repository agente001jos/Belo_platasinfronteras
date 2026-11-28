"""EXOPHOS Judge: pure deterministic policy gate (LLM can never override)."""
from __future__ import annotations

from decimal import Decimal
from backend.domain.fraud_rules import Tier1Assessment
from backend.domain.models import (
    Evidencias,
    FrictionLevel,
    PlanMision,
    ReporteShadow,
    TxState,
    Veredicto,
)

SEVERITY = {
    FrictionLevel.VERDE: 0,
    FrictionLevel.AMBAR: 1,
    FrictionLevel.ROJO: 2,
}


def run_judge(
    *,
    trace_id: str,
    tx_id: str,
    idempotency_key: str,
    tier1: Tier1Assessment,
    plan: PlanMision,
    evidencias: Evidencias | None,
    shadow: ReporteShadow | None,
    tier1_ms: float,
    total_ms: float,
    agents_invoked: list[str],
    amount_usd: Decimal,
    saved_usd: Decimal,
    trusted_cosigner_label: str,
) -> Veredicto:
    """Deterministically compute graduated friction; never downgrade a Tier 1 block."""
    combined_rules = list(tier1.rules_triggered)
    final_friction = tier1.friction

    if shadow is not None:
        combined_rules.extend(shadow.alerts)
        if SEVERITY[shadow.shadow_recommendation] > SEVERITY[final_friction]:
            final_friction = shadow.shadow_recommendation

    if final_friction == FrictionLevel.VERDE:
        headline = f"Pago verificado a {tier1.resolved_recipient_name}"
        explanation = (
            f"Destino confiable y firma verificada en {tier1_ms:.1f} ms. "
            f"Ahorras aprox. USD {saved_usd} frente a canales tradicionales (6.8%)."
        )
        action = "one_tap"
        cooling = 0
        cosigner = None
    elif final_friction == FrictionLevel.AMBAR:
        headline = f"Confirma antes de pagar a {tier1.resolved_recipient_name}"
        explanation = (
            f"Destinatario nuevo o monto inusual (llave/CPF real: {tier1.resolved_recipient_key or 'sin CPF'}). "
            "Verifica que el titular coincida antes de firmar."
        )
        action = "confirm_real_identity"
        cooling = 0
        cosigner = None
    else:
        headline = "Pago detenido por tu seguridad (Bóveda 15 min)"
        if "shadow_preauth_b_duplicate" in combined_rules:
            explanation = (
                "Detectamos una preautorización previa (#B) ya liberada para este comercio y monto. "
                "Detuvimos el cobro para evitarte un cargo duplicado."
            )
        elif "shadow_prompt_injection_blocked" in combined_rules:
            explanation = (
                "La nota o factura contiene instrucciones ocultas maliciosas (Prompt Injection). "
                "Bloqueamos la operación de forma determinista."
            )
        elif "qr_crc16_tampered" in combined_rules or any(
            r.startswith("qr_amount_mismatch") for r in combined_rules
        ):
            explanation = (
                "El QR Pix fue adulterado (CRC16 inválido o monto distinto al que declaraste). "
                "No escanees ni transfieras a este código."
            )
        else:
            explanation = (
                "Patrón de coerción o vaciado rápido de tu bolsillo USDT 10% APY. "
                f"Activamos enfriamiento de 15 min y co-firma con {trusted_cosigner_label}."
            )
        action = "cooling_vault_15m"
        cooling = 15
        cosigner = trusted_cosigner_label

    return Veredicto(
        trace_id=trace_id,
        tx_id=tx_id,
        idempotency_key=idempotency_key,
        friction=final_friction,
        tx_state=TxState.PENDIENTE,
        headline_es=headline,
        explanation_es=explanation,
        required_action=action,
        cooling_minutes=cooling,
        trusted_cosigner=cosigner,
        tier1_ms=round(tier1_ms, 2),
        total_ms=round(total_ms, 2),
        agents_invoked=agents_invoked,
        parsed_qr=tier1.parsed_qr,
        amount_usd=amount_usd,
        traditional_fee_saved_usd=saved_usd,
        rules_triggered=combined_rules,
        plan=plan,
        evidencias=evidencias,
        shadow=shadow,
    )
