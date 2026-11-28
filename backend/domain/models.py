"""Typed domain contracts for Belo Pulso + Mesa (EPAM + EXOPHOS)."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator

MAX_MONEY = Decimal("1000000")


def _parse_finite_decimal(value: Any, max_val: Decimal = MAX_MONEY) -> Decimal:
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("Valor numérico inválido.") from exc
    if not dec.is_finite():
        raise ValueError("El valor numérico debe ser finito.")
    if dec > max_val:
        raise ValueError(f"El valor excede el máximo permitido ({max_val}).")
    return dec


class FrictionLevel(str, Enum):
    VERDE = "VERDE"
    AMBAR = "AMBAR"
    ROJO = "ROJO"


class TxState(str, Enum):
    CREADA = "creada"
    PENDIENTE = "pendiente"
    CONFIRMADA = "confirmada"
    CANCELADA = "cancelada"
    FALLIDA = "fallida"
    DESCONOCIDA = "desconocida"


class ParsedEmvcoQr(BaseModel):
    raw_payload: str
    is_valid_format: bool = False
    crc_valid: bool = False
    crc_expected: str = ""
    crc_found: str = ""
    pix_key: str = ""
    pix_gui: str = ""
    merchant_name: str = ""
    merchant_city: str = ""
    country_code: str = ""
    currency_code: str = ""
    currency_iso: str = "BRL"
    amount: Decimal | None = None
    txid: str = ""
    description: str = ""
    errors: list[str] = Field(default_factory=list)


class PulsoEvaluateRequest(BaseModel):
    qr_payload: str = Field(default="", max_length=2048)
    recipient_label: str = Field(default="", max_length=160)
    recipient_key: str = Field(default="", max_length=160)
    declared_amount: Decimal = Field(gt=Decimal("0"), le=MAX_MONEY)
    currency: Literal["BRL", "USD", "USDT", "ARS", "COP", "MXN", "CLP", "PEN"] = "BRL"
    source_pocket: Literal["wallet_main", "usdt_yield_10"] = "wallet_main"
    active_unknown_call: bool = False
    chat_context: str = Field(default="", max_length=2000)
    note: str = Field(default="", max_length=2000)
    merchant_ref: str = Field(default="", max_length=160)
    idempotency_key: str = Field(min_length=6, max_length=120)

    @field_validator("declared_amount", mode="before")
    @classmethod
    def _validate_declared_amount(cls, v: Any) -> Decimal:
        return _parse_finite_decimal(v)


class PlanMision(BaseModel):
    trace_id: str
    mission_type: Literal["pulso_guard", "mesa_split", "direct_read"]
    requires_agents: bool
    steps: list[str]
    budget_limit_usd: Decimal = Decimal("0.02")


class Evidencias(BaseModel):
    trace_id: str
    mode: Literal["openrouter_live", "gemini_live", "deterministic_fallback"]
    model_used: str = ""
    extracted_signals: list[str] = Field(default_factory=list)
    suspected_scam_phrases: list[str] = Field(default_factory=list)
    prompt_injection_detected: bool = False
    uncertainty: Decimal = Decimal("0.00")
    summary_es: str = ""


class ReporteShadow(BaseModel):
    trace_id: str
    alerts: list[str] = Field(default_factory=list)
    preauth_b_conflict: bool = False
    coercion_score: int = 0
    prompt_injection_blocked: bool = False
    shadow_recommendation: FrictionLevel = FrictionLevel.VERDE
    audit_note_es: str = ""


class Veredicto(BaseModel):
    trace_id: str
    tx_id: str
    idempotency_key: str
    friction: FrictionLevel
    tx_state: TxState
    headline_es: str
    explanation_es: str
    required_action: Literal["one_tap", "confirm_real_identity", "cooling_vault_15m"]
    cooling_minutes: int = 0
    trusted_cosigner: str | None = None
    tier1_ms: float
    total_ms: float
    agents_invoked: list[str] = Field(default_factory=list)
    parsed_qr: ParsedEmvcoQr | None = None
    amount_usd: Decimal
    traditional_fee_saved_usd: Decimal
    rules_triggered: list[str] = Field(default_factory=list)
    plan: PlanMision
    evidencias: Evidencias | None = None
    shadow: ReporteShadow | None = None


class SplitParticipant(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    belotag: str = Field(min_length=2, max_length=40)
    country: Literal["CO", "BR", "AR", "MX", "CL", "PE", "US", "VE"]
    currency: Literal["COP", "BRL", "ARS", "MXN", "CLP", "PEN", "USD", "USDT"]
    weight: Decimal = Field(default=Decimal("1"), gt=Decimal("0"), le=Decimal("1000"))

    @field_validator("weight", mode="before")
    @classmethod
    def _validate_weight(cls, v: Any) -> Decimal:
        return _parse_finite_decimal(v, max_val=Decimal("1000"))


class SplitBillRequest(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    total_amount: Decimal = Field(gt=Decimal("0"), le=MAX_MONEY)
    bill_currency: Literal["BRL", "USD", "USDT", "ARS", "COP", "MXN", "CLP", "PEN"] = "BRL"
    participants: list[SplitParticipant] = Field(min_length=2, max_length=12)
    auto_retain_pct: Decimal = Field(default=Decimal("20"), ge=Decimal("0"), le=Decimal("100"))
    pocket_name: str = Field(default="Viaje LATAM · USDT 10% APY", max_length=120)
    idempotency_key: str = Field(min_length=6, max_length=120)

    @field_validator("total_amount", mode="before")
    @classmethod
    def _validate_total(cls, v: Any) -> Decimal:
        return _parse_finite_decimal(v)

    @field_validator("auto_retain_pct", mode="before")
    @classmethod
    def _validate_retain(cls, v: Any) -> Decimal:
        return _parse_finite_decimal(v, max_val=Decimal("100"))


class PocketTransferRequest(BaseModel):
    pocket_id: str = Field(min_length=2, max_length=64)
    amount_usdt: Decimal = Field(gt=Decimal("0"), le=MAX_MONEY)
    direction: Literal["deposit", "withdraw"] = "deposit"
    idempotency_key: str = Field(min_length=6, max_length=120)

    @field_validator("amount_usdt", mode="before")
    @classmethod
    def _validate_amount(cls, v: Any) -> Decimal:
        return _parse_finite_decimal(v)


class ApproveTxRequest(BaseModel):
    tx_id: str = Field(min_length=3, max_length=64)
    idempotency_key: str = Field(min_length=6, max_length=120)
    confirmed_identity_mirror: bool = False
    trusted_cosign_code: str = Field(default="", max_length=64)
    simulate_network_timeout: bool = False


class ReconcileTxRequest(BaseModel):
    tx_id: str = Field(min_length=3, max_length=64)
    gateway_outcome: Literal["confirmed", "not_found"] = "confirmed"
