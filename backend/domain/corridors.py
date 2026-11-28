"""Pure Decimal cross-border corridor comparison against World Bank RPW benchmarks."""
from __future__ import annotations

from decimal import Decimal, localcontext
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from backend.domain.fx_treasury import from_usd, projected_annual_yield_usdt, quantize_money
from backend.domain.models import MAX_MONEY, _parse_finite_decimal

CorridorId = Literal["US_CO_CASHAPP", "AR_BR_PIX", "US_VE_PE_LINK", "CO_MX_TWIN"]

CORRIDOR_SPECS: dict[str, dict[str, Any]] = {
    "US_CO_CASHAPP": {
        "label": "EE. UU. → Colombia (Cash App)",
        "origin_country": "US",
        "dst_country": "CO",
        "dst_currency": "COP",
        "belo_rail": "Cash App + Lightning · 0% receptor",
        "belo_speed": "~6s",
        "traditional_speed": "1–3 días (Payoneer / banco)",
        "traditional_fee_pct": Decimal("0.0496"),
        "traditional_fee_label": "4.96%",
        "source_note": "LatamFintech / BanRep (4,96%) vs Belo Cash App (~6s, 0% receptor)",
    },
    "AR_BR_PIX": {
        "label": "Argentina / CO → Brasil (Pix)",
        "origin_country": "AR",
        "dst_country": "BR",
        "dst_currency": "BRL",
        "belo_rail": "Pix Belo en tiempo real · 0% envío",
        "belo_speed": "<3s",
        "traditional_speed": "1–2 días / tarjeta turista",
        "traditional_fee_pct": Decimal("0.0680"),
        "traditional_fee_label": "6.80%",
        "source_note": "Spread tarjeta / remesa (6,80%) vs Belo Pix (<3s, 0% envío)",
    },
    "US_VE_PE_LINK": {
        "label": "EE. UU. → VE / PE (Link USDC)",
        "origin_country": "US",
        "dst_country": "VE",
        "dst_currency": "USDT",
        "belo_rail": "Link USDC + Cash App · 0% receptor",
        "belo_speed": "<10s",
        "traditional_speed": "2–3 días (remesadora)",
        "traditional_fee_pct": Decimal("0.0636"),
        "traditional_fee_label": "6.36%",
        "source_note": "Banco Mundial RPW Q3 2025 (6,36%) vs Link USDC (<10s, 0%)",
    },
    "CO_MX_TWIN": {
        "label": "Colombia → México ($belotag)",
        "origin_country": "CO",
        "dst_country": "MX",
        "dst_currency": "MXN",
        "belo_rail": "Twin Finance · $belotag 0% fee",
        "belo_speed": "1s",
        "traditional_speed": "2–3 días (SWIFT)",
        "traditional_fee_pct": Decimal("0.0564"),
        "traditional_fee_label": "5.64%",
        "source_note": "Banco Mundial RPW LAC (5,64%) vs Twin Finance (1s, 0%)",
    },
}


class CorridorQuoteRequest(BaseModel):
    corridor_id: CorridorId = "US_CO_CASHAPP"
    amount_usd: Decimal = Field(default=Decimal("200.00"), gt=Decimal("0"), le=MAX_MONEY)
    save_in_usdt_apy: bool = True

    @field_validator("amount_usd", mode="before")
    @classmethod
    def _validate_amount(cls, v: Any) -> Decimal:
        return _parse_finite_decimal(v)


def list_corridors() -> list[dict[str, str]]:
    """Return metadata for the 4 verified LATAM cross-border corridors."""
    return [
        {
            "corridor_id": cid,
            "label": spec["label"],
            "dst_currency": spec["dst_currency"],
            "belo_rail": spec["belo_rail"],
            "belo_speed": spec["belo_speed"],
            "traditional_speed": spec["traditional_speed"],
            "traditional_fee_label": spec["traditional_fee_label"],
            "source_note": spec["source_note"],
        }
        for cid, spec in CORRIDOR_SPECS.items()
    ]


def quote_corridor(req: CorridorQuoteRequest) -> dict[str, str]:
    """Compare Belo 0% instant rail vs World Bank RPW / traditional corridor cost."""
    spec = CORRIDOR_SPECS[req.corridor_id]
    with localcontext() as ctx:
        ctx.prec = 28
        amount_usd = quantize_money(req.amount_usd)
        traditional_loss_usd = quantize_money(amount_usd * spec["traditional_fee_pct"])
        traditional_net_usd = quantize_money(amount_usd - traditional_loss_usd)
        dst_currency = spec["dst_currency"]
        belo_local = from_usd(amount_usd, dst_currency)
        traditional_local = from_usd(traditional_net_usd, dst_currency)
        annual_yield = (
            projected_annual_yield_usdt(amount_usd) if req.save_in_usdt_apy else Decimal("0.00")
        )

    return {
        "corridor_id": req.corridor_id,
        "label": spec["label"],
        "dst_currency": dst_currency,
        "belo_rail": spec["belo_rail"],
        "belo_speed": spec["belo_speed"],
        "traditional_speed": spec["traditional_speed"],
        "traditional_fee_label": spec["traditional_fee_label"],
        "source_note": spec["source_note"],
        "amount_usd": str(amount_usd),
        "belo_fee_usd": "0.00",
        "traditional_loss_usd": str(traditional_loss_usd),
        "net_saved_usd": str(traditional_loss_usd),
        "belo_local_amount": str(belo_local),
        "traditional_local_amount": str(traditional_local),
        "annual_yield_if_saved_usdt": str(annual_yield),
    }
