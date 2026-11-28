"""Pure EMVCo Pix/QR TLV parser and CRC16-CCITT (0x1021) validator."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from backend.domain.models import ParsedEmvcoQr

CURRENCY_BY_NUMERIC = {
    "986": "BRL",
    "840": "USD",
    "170": "COP",
    "032": "ARS",
    "484": "MXN",
    "152": "CLP",
    "604": "PEN",
}
NUMERIC_BY_CURRENCY = {v: k for k, v in CURRENCY_BY_NUMERIC.items()}


def crc16_ccitt(data: str) -> str:
    """Compute EMVCo standard CRC16-CCITT (poly 0x1021, init 0xFFFF)."""
    crc = 0xFFFF
    for byte in data.encode("utf-8"):
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return f"{crc:04X}"


def _parse_tlv_bytes(raw: bytes) -> tuple[dict[str, str], list[str]]:
    tags: dict[str, str] = {}
    errors: list[str] = []
    idx, total = 0, len(raw)
    while idx < total:
        if idx + 4 > total:
            errors.append("tlv_truncated_header")
            break
        tag = raw[idx : idx + 2].decode("ascii", errors="replace")
        len_bytes = raw[idx + 2 : idx + 4]
        if not len_bytes.isdigit():
            errors.append(f"tlv_invalid_length_at_{idx}")
            break
        length = int(len_bytes)
        start, end = idx + 4, idx + 4 + length
        if end > total:
            errors.append(f"tlv_value_overflow_tag_{tag}")
            break
        tags[tag] = raw[start:end].decode("utf-8", errors="replace")
        idx = end
    return tags, errors


def _parse_tlv_chars(payload: str) -> tuple[dict[str, str], list[str]]:
    tags: dict[str, str] = {}
    errors: list[str] = []
    idx, total = 0, len(payload)
    while idx < total:
        if idx + 4 > total:
            errors.append("tlv_truncated_header")
            break
        tag, length_str = payload[idx : idx + 2], payload[idx + 2 : idx + 4]
        if not length_str.isdigit():
            errors.append(f"tlv_invalid_length_at_{idx}")
            break
        start, end = idx + 4, idx + 4 + int(length_str)
        if end > total:
            errors.append(f"tlv_value_overflow_tag_{tag}")
            break
        tags[tag] = payload[start:end]
        idx = end
    return tags, errors


def _parse_tlv(payload: str) -> tuple[dict[str, str], list[str]]:
    tags, errors = _parse_tlv_bytes(payload.encode("utf-8"))
    if errors and payload.encode("utf-8") != payload.encode("latin-1", errors="ignore"):
        c_tags, c_errors = _parse_tlv_chars(payload)
        if not c_errors:
            return c_tags, c_errors
    return tags, errors


def parse_emvco_qr(payload: str) -> ParsedEmvcoQr:
    """Parse an EMVCo QR string and verify CRC16-CCITT deterministically."""
    cleaned = (payload or "").strip()
    if not cleaned:
        return ParsedEmvcoQr(raw_payload="", errors=["empty_payload"])

    tags, errors = _parse_tlv(cleaned)
    result = ParsedEmvcoQr(raw_payload=cleaned, errors=errors)

    if "63" not in tags or len(tags["63"]) != 4 or len(cleaned) < 8 or cleaned[-8:-4] != "6304":
        result.errors.append(
            "missing_or_invalid_crc_tag_63" if "63" not in tags or len(tags["63"]) != 4 else "malformed_crc_position"
        )
    else:
        crc_found = cleaned[-4:].upper()
        crc_expected = crc16_ccitt(cleaned[:-4])
        result.crc_found = crc_found
        result.crc_expected = crc_expected
        result.crc_valid = crc_found == crc_expected
        if not result.crc_valid:
            result.errors.append(f"crc_mismatch_{crc_found}_vs_{crc_expected}")

    if "26" in tags:
        sub26, sub_err = _parse_tlv(tags["26"])
        result.errors.extend(sub_err)
        result.pix_gui = sub26.get("00", "")
        result.pix_key = sub26.get("01", "") or sub26.get("25", "")
        result.description = sub26.get("02", "")

    if "62" in tags:
        sub62, sub62_err = _parse_tlv(tags["62"])
        result.errors.extend(sub62_err)
        result.txid = sub62.get("05", "")

    result.currency_code = tags.get("53", "")
    if result.currency_code:
        if result.currency_code in CURRENCY_BY_NUMERIC:
            result.currency_iso = CURRENCY_BY_NUMERIC[result.currency_code]
        else:
            result.currency_iso = "UNK"
            result.errors.append("unsupported_currency_tag_53")
    result.country_code = tags.get("58", "")
    result.merchant_name = tags.get("59", "")
    result.merchant_city = tags.get("60", "")

    if "54" in tags and tags["54"]:
        try:
            amt = Decimal(tags["54"])
            if not amt.is_finite() or amt <= Decimal("0"):
                result.errors.append("invalid_amount_tag_54")
            else:
                result.amount = amt
        except InvalidOperation:
            result.errors.append("invalid_amount_tag_54")

    blocking = {"invalid_amount_tag_54", "unsupported_currency_tag_53"}
    result.is_valid_format = (
        tags.get("00") == "01"
        and bool(result.merchant_name)
        and bool(result.country_code)
        and not any(e.startswith("tlv_") or e in blocking for e in result.errors)
    )
    return result


def _truncate_utf8(value: str, max_bytes: int = 99) -> str:
    raw = value.encode("utf-8")
    if len(raw) <= max_bytes:
        return value
    return raw[:max_bytes].decode("utf-8", errors="ignore")


def _tlv(tag: str, value: str) -> str:
    safe_val = _truncate_utf8(value, 99)
    byte_len = len(safe_val.encode("utf-8"))
    return f"{tag}{byte_len:02d}{safe_val}"


def build_emvco_pix_payload(
    pix_key: str,
    merchant_name: str,
    merchant_city: str,
    amount: Decimal | None = None,
    country_code: str = "BR",
    currency_iso: str = "BRL",
    txid: str = "BELO001",
    description: str = "",
    tamper_crc: bool = False,
) -> str:
    """Build an authentic EMVCo Pix BR Code payload (UTF-8 byte TLV lengths)."""
    mai = _tlv("00", "br.gov.bcb.pix") + _tlv("01", pix_key)
    if description:
        mai += _tlv("02", _truncate_utf8(description, 40))
    parts = [
        _tlv("00", "01"),
        _tlv("26", mai),
        _tlv("52", "0000"),
        _tlv("53", NUMERIC_BY_CURRENCY.get(currency_iso, "986")),
    ]
    if amount is not None:
        parts.append(_tlv("54", f"{amount.quantize(Decimal('0.01'))}"))
    parts.extend(
        [
            _tlv("58", country_code[:2].upper()),
            _tlv("59", _truncate_utf8(merchant_name, 25)),
            _tlv("60", _truncate_utf8(merchant_city, 15)),
            _tlv("62", _tlv("05", _truncate_utf8(txid, 25))),
        ]
    )
    body = "".join(parts) + "6304"
    crc = crc16_ccitt(body)
    if tamper_crc:
        crc = "DEAD" if crc != "DEAD" else "BEEF"
    return body + crc
