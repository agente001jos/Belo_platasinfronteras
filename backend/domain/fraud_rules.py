"""Tier 1 (<30 ms) deterministic pre-signature fraud & coercion rules."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from backend.domain.emvco_parser import parse_emvco_qr
from backend.domain.models import FrictionLevel, ParsedEmvcoQr, PulsoEvaluateRequest


@dataclass
class Tier1Assessment:
    friction: FrictionLevel
    rules_triggered: list[str] = field(default_factory=list)
    parsed_qr: ParsedEmvcoQr | None = None
    is_whitelisted_contact: bool = False
    resolved_recipient_name: str = ""
    resolved_recipient_key: str = ""


def evaluate_tier1_rules(
    req: PulsoEvaluateRequest,
    trusted_contacts: list[dict],
    yield_balance_usdt: Decimal,
    amount_usd: Decimal,
) -> Tier1Assessment:
    """Run fast, zero-LLM deterministic checks before signing any payment."""
    rules: list[str] = []
    friction = FrictionLevel.VERDE
    parsed_qr: ParsedEmvcoQr | None = None

    if req.qr_payload.strip():
        parsed_qr = parse_emvco_qr(req.qr_payload)
        if not parsed_qr.is_valid_format:
            rules.append("qr_invalid_emvco_format")
            friction = FrictionLevel.ROJO
        if not parsed_qr.crc_valid:
            rules.append("qr_crc16_tampered")
            friction = FrictionLevel.ROJO
        expected_qr_iso = "USD" if req.currency == "USDT" else req.currency
        if parsed_qr.currency_code and parsed_qr.currency_iso != expected_qr_iso:
            rules.append(
                f"qr_currency_mismatch_qr_{parsed_qr.currency_iso}_vs_declared_{req.currency}"
            )
            friction = FrictionLevel.ROJO
        if parsed_qr.amount is not None:
            if abs(parsed_qr.amount - req.declared_amount) > Decimal("0.01"):
                rules.append(
                    f"qr_amount_mismatch_qr_{parsed_qr.amount}_vs_declared_{req.declared_amount}"
                )
                friction = FrictionLevel.ROJO

    recipient_key = (
        parsed_qr.pix_key.strip() if parsed_qr is not None else req.recipient_key.strip()
    )
    recipient_name = (
        (parsed_qr.merchant_name if parsed_qr and parsed_qr.merchant_name else "")
        or req.recipient_label.strip()
        or "Destinatario no identificado"
    )

    # Whitelist strictly by cryptographic/real key or $belotag, never by editable label.
    known_keys = {c["key"].lower() for c in trusted_contacts}
    known_tags = {c["belotag"].lower() for c in trusted_contacts}
    normalized_key = recipient_key.strip().lower()
    is_whitelisted = bool(normalized_key) and (
        normalized_key in known_keys or normalized_key in known_tags
    )

    drain_ratio = (
        amount_usd / yield_balance_usdt
        if yield_balance_usdt > Decimal("0")
        else Decimal("0")
    )
    draining_yield = req.source_pocket == "usdt_yield_10" and drain_ratio >= Decimal("0.85")
    if draining_yield:
        rules.append("yield_pocket_high_drain")

    if req.active_unknown_call and not is_whitelisted:
        rules.append("active_unknown_call_with_new_recipient")
        if draining_yield or amount_usd >= Decimal("150"):
            rules.append("coercion_trifecta_call_drain_unseen")
            friction = FrictionLevel.ROJO
        elif friction != FrictionLevel.ROJO:
            friction = FrictionLevel.AMBAR

    if not is_whitelisted and amount_usd >= Decimal("250") and friction == FrictionLevel.VERDE:
        rules.append("first_time_high_value_recipient")
        friction = FrictionLevel.AMBAR

    if parsed_qr and parsed_qr.crc_valid and not is_whitelisted and amount_usd >= Decimal("80"):
        if friction == FrictionLevel.VERDE:
            rules.append("new_pix_merchant_verify_identity")
            friction = FrictionLevel.AMBAR

    if not recipient_key and friction == FrictionLevel.VERDE:
        rules.append("missing_recipient_key_verify_identity")
        friction = FrictionLevel.AMBAR

    return Tier1Assessment(
        friction=friction,
        rules_triggered=rules,
        parsed_qr=parsed_qr,
        is_whitelisted_contact=is_whitelisted,
        resolved_recipient_name=recipient_name,
        resolved_recipient_key=recipient_key,
    )
