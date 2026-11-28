"""Dependency providers: session-bound user_tag + Singleton adapters."""
from __future__ import annotations

import os
import re
from pathlib import Path
from fastapi import Header, HTTPException

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.orchestrator import PulsoOrchestrator

ROOT_DIR = Path(__file__).resolve().parents[2]
BELOTAG_RE = re.compile(r"^\$[a-z0-9._-]{2,30}$")


def get_session_user_tag(
    x_belo_session_tag: str | None = Header(default=None),
) -> str:
    """Resolve authenticated $belotag from session header (never from request body)."""
    default_tag = os.getenv("BELO_DEFAULT_TAG", "$santi.latam").strip() or "$santi.latam"
    if x_belo_session_tag is None or not x_belo_session_tag.strip():
        return default_tag
    cleaned = x_belo_session_tag.strip()
    if not BELOTAG_RE.match(cleaned):
        raise HTTPException(status_code=400, detail="Header X-Belo-Session-Tag inválido.")
    return cleaned


def get_ledger() -> LedgerSqliteAdapter:
    raw_db = os.getenv("DB_PATH", "").strip()
    if not raw_db:
        return LedgerSqliteAdapter(db_path=None)
    candidate = Path(raw_db)
    resolved = candidate if candidate.is_absolute() else (ROOT_DIR / candidate)
    return LedgerSqliteAdapter(db_path=resolved)


def get_feed() -> SyntheticFeedAdapter:
    return SyntheticFeedAdapter()


def get_orchestrator() -> PulsoOrchestrator:
    return PulsoOrchestrator(ledger=get_ledger(), feed=get_feed())
