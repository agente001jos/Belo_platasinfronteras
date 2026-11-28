"""Exact Decimal FX engine, Twin Finance 0% splits, and Spread-Aware USDT pockets."""
from __future__ import annotations

from decimal import Decimal, ROUND_DOWN, ROUND_HALF_EVEN, localcontext
from backend.domain.models import SplitBillRequest

Q2 = Decimal("0.01")
Q6 = Decimal("0.000001")

RATES_PER_USD: dict[str, Decimal] = {
    "USD": Decimal("1.000000"),
    "USDT": Decimal("1.000000"),
    "BRL": Decimal("5.750000"),
    "COP": Decimal("4380.000000"),
    "ARS": Decimal("1120.000000"),
    "MXN": Decimal("20.200000"),
    "CLP": Decimal("970.000000"),
    "PEN": Decimal("3.760000"),
}

TRADITIONAL_REMITTANCE_FEE_PCT = Decimal("0.068")
USDT_ANNUAL_APY = Decimal("0.10")
CARD_SPREAD_PENALTY_PCT = Decimal("0.018")


def _rate_for(currency: str) -> Decimal:
    if currency not in RATES_PER_USD:
        raise ValueError(f"Moneda no soportada: {currency}")
    return RATES_PER_USD[currency]


def quantize_money(amount: Decimal) -> Decimal:
    return amount.quantize(Q2, rounding=ROUND_HALF_EVEN)


def to_usd(amount: Decimal, currency: str) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 28
        return quantize_money(amount / _rate_for(currency))


def from_usd(amount_usd: Decimal, currency: str) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 28
        return quantize_money(amount_usd * _rate_for(currency))


def convert_exact(amount: Decimal, src: str, dst: str) -> Decimal:
    if src == dst:
        return quantize_money(amount)
    with localcontext() as ctx:
        ctx.prec = 28
        usd = amount / _rate_for(src)
        return quantize_money(usd * _rate_for(dst))


def traditional_savings_usd(amount_usd: Decimal) -> Decimal:
    return quantize_money(amount_usd * TRADITIONAL_REMITTANCE_FEE_PCT)


def projected_annual_yield_usdt(principal_usdt: Decimal) -> Decimal:
    return quantize_money(principal_usdt * USDT_ANNUAL_APY)


def compute_mesa_split(req: SplitBillRequest) -> dict:
    """Compute cent-accurate cross-border split via Largest Remainder Method."""
    with localcontext() as ctx:
        ctx.prec = 28
        total_usd = to_usd(req.total_amount, req.bill_currency)
        min_usd = Decimal("0.01") * len(req.participants)
        if total_usd < min_usd:
            raise ValueError(
                f"El monto mínimo equivalente para dividir entre {len(req.participants)} personas es ${min_usd} USD."
            )
        total_weight = sum((p.weight for p in req.participants), Decimal("0"))
        if total_weight <= Decimal("0"):
            raise ValueError("El peso total de los participantes debe ser positivo.")

        total_cents = int((total_usd * Decimal("100")).to_integral_value(rounding=ROUND_HALF_EVEN))
        exact_cents = [(Decimal(total_cents) * p.weight) / total_weight for p in req.participants]
        floor_cents = [int(c.to_integral_value(rounding=ROUND_DOWN)) for c in exact_cents]
        remainder = total_cents - sum(floor_cents)
        order = sorted(
            range(len(req.participants)),
            key=lambda i: (exact_cents[i] - Decimal(floor_cents[i]), -i),
            reverse=True,
        )
        for i in order[:remainder]:
            floor_cents[i] += 1

        shares: list[dict] = []
        for idx, p in enumerate(req.participants):
            part_usd = (Decimal(floor_cents[idx]) / Decimal("100")).quantize(Q2)
            local_amount = from_usd(part_usd, p.currency)
            rail = (
                "Cash App (<10s · 0% fee)"
                if p.country == "US"
                else "Twin Finance · Belo ($belotag · 0% fee)"
            )
            shares.append(
                {
                    "name": p.name,
                    "belotag": p.belotag,
                    "country": p.country,
                    "currency": p.currency,
                    "share_usd": str(part_usd),
                    "share_local": str(local_amount),
                    "rail": rail,
                    "belo_fee_usd": "0.00",
                    "traditional_fee_saved_usd": str(traditional_savings_usd(part_usd)),
                }
            )

        retain_usd = quantize_money(total_usd * (req.auto_retain_pct / Decimal("100")))
        avoided_spread_usd = quantize_money(retain_usd * CARD_SPREAD_PENALTY_PCT)
        annual_yield_usd = projected_annual_yield_usdt(retain_usd)
        sum_check_usd = sum((Decimal(s["share_usd"]) for s in shares), Decimal("0.00"))

        return {
            "title": req.title,
            "bill_currency": req.bill_currency,
            "total_bill_amount": str(quantize_money(req.total_amount)),
            "total_usd": str(total_usd),
            "exact_sum_usd": str(quantize_money(sum_check_usd)),
            "rounding_error_usd": str(quantize_money(total_usd - sum_check_usd)),
            "belo_total_fee_usd": "0.00",
            "traditional_fee_saved_usd": str(traditional_savings_usd(total_usd)),
            "shares": shares,
            "anti_pasamanos": {
                "pocket_name": req.pocket_name,
                "auto_retain_pct": str(req.auto_retain_pct),
                "retained_usdt": str(retain_usd),
                "projected_annual_yield_usdt": str(annual_yield_usd),
                "spread_saved_usd": str(avoided_spread_usd),
                "strategy_note_es": (
                    f"Spread-Aware: conservas {retain_usd} USDT rindiendo 10% APY "
                    f"(+{annual_yield_usd} USDT/año) en lugar de liquidar y perder {avoided_spread_usd} USD en spread."
                ),
            },
        }
