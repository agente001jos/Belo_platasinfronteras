"""Singleton loader for the 40-transaction LATAM synthetic feed and Golden Evals."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class SyntheticFeedAdapter:
    """Singleton read-only provider for synthetic LATAM data & eval specs."""

    _instance: SyntheticFeedAdapter | None = None

    def __new__(cls) -> SyntheticFeedAdapter:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._feed_cache = None
            cls._instance._evals_cache = None
        return cls._instance

    def load_feed(self) -> dict[str, Any]:
        if self._feed_cache is None:
            path = DATA_DIR / "synthetic_latam_40.json"
            self._feed_cache = json.loads(path.read_text(encoding="utf-8"))
        return self._feed_cache

    def load_golden_evals(self) -> list[dict[str, Any]]:
        if self._evals_cache is None:
            path = DATA_DIR / "golden_evals_10.json"
            self._evals_cache = json.loads(path.read_text(encoding="utf-8"))["cases"]
        return self._evals_cache

    def get_trusted_contacts(self) -> list[dict[str, Any]]:
        return list(self.load_feed()["trusted_contacts"])

    def get_transactions(self) -> list[dict[str, Any]]:
        return list(self.load_feed()["transactions"])

    def find_released_preauth(
        self,
        merchant_hint: str,
        amount_local: str,
        currency: str | None = None,
    ) -> dict[str, Any] | None:
        hint = (merchant_hint or "").lower().strip()
        if len(hint) < 3:
            return None
        for tx in self.get_transactions():
            if tx.get("status") != "preauth_released":
                continue
            if currency and tx.get("currency") != currency:
                continue
            name_match = hint in tx["counterparty"].lower() or tx["counterparty"].lower() in hint
            ref_match = hint in tx.get("merchant_ref", "").lower()
            amt_match = str(tx["amount_local"]) == str(amount_local)
            if (name_match or ref_match) and amt_match:
                return tx
        return None
