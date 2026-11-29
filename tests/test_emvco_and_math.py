"""Unit tests for EMVCo CRC16-CCITT parser and exact Decimal FX/split math."""
from decimal import Decimal

from backend.domain.emvco_parser import build_emvco_pix_payload, crc16_ccitt, parse_emvco_qr
from backend.domain.fx_treasury import compute_mesa_split, to_usd, traditional_savings_usd
from backend.domain.models import SplitBillRequest, SplitParticipant


def test_emvco_valid_payload_passes_crc16() -> None:
    qr = build_emvco_pix_payload(
        pix_key="12345678000195",
        merchant_name="Cafe Cultura Floripa",
        merchant_city="FLORIANOPOLIS",
        amount=Decimal("42.50"),
        txid="CAFE01",
    )
    parsed = parse_emvco_qr(qr)
    assert parsed.is_valid_format is True
    assert parsed.crc_valid is True
    assert parsed.pix_key == "12345678000195"
    assert parsed.merchant_name == "Cafe Cultura Floripa"
    assert parsed.amount == Decimal("42.50")
    assert parsed.country_code == "BR"
    assert parsed.currency_iso == "BRL"


def test_emvco_tampered_crc_is_rejected() -> None:
    qr = build_emvco_pix_payload(
        pix_key="99988877766",
        merchant_name="Tienda Playa",
        merchant_city="FLORIANOPOLIS",
        amount=Decimal("420.00"),
        tamper_crc=True,
    )
    parsed = parse_emvco_qr(qr)
    assert parsed.crc_valid is False
    assert any(e.startswith("crc_mismatch_") for e in parsed.errors)
    assert len(crc16_ccitt("0002016304")) == 4


def test_decimal_split_has_zero_rounding_error_across_3_and_4_currencies() -> None:
    req = SplitBillRequest(
        title="Asado Fronterizo",
        total_amount=Decimal("100.00"),
        bill_currency="USD",
        auto_retain_pct=Decimal("20"),
        idempotency_key="test_split_3way_01",
        participants=[
            SplitParticipant(name="A", belotag="$a", country="CO", currency="COP"),
            SplitParticipant(name="B", belotag="$b", country="BR", currency="BRL"),
            SplitParticipant(name="C", belotag="$c", country="AR", currency="ARS"),
        ],
    )
    res = compute_mesa_split(req)
    assert res["total_usd"] == "100.00"
    assert res["exact_sum_usd"] == "100.00"
    assert res["rounding_error_usd"] == "0.00"
    assert res["anti_pasamanos"]["retained_usdt"] == "20.00"
    assert res["anti_pasamanos"]["projected_annual_yield_usdt"] == "2.00"
    assert traditional_savings_usd(to_usd(Decimal("575.00"), "BRL")) == Decimal("6.80")
