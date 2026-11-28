"""Routes for KIS 3 ('Modo Juez Técnico': Outbox audit + 10-case Golden Dataset)."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.eval_runner import run_golden_eval_suite
from backend.api.deps import get_feed, get_ledger, get_session_user_tag

router = APIRouter(prefix="/api", tags=["audit"])


@router.get("/audit/outbox")
def audit_outbox(ledger: LedgerSqliteAdapter = Depends(get_ledger)) -> dict:
    return {
        "outbox_events": ledger.recent_outbox(limit=30),
        "transactions": ledger.recent_transactions(limit=20),
    }


@router.post("/evals/run")
def run_evals(
    user_tag: str = Depends(get_session_user_tag),
    ledger: LedgerSqliteAdapter = Depends(get_ledger),
    feed: SyntheticFeedAdapter = Depends(get_feed),
) -> dict:
    return run_golden_eval_suite(ledger=ledger, feed=feed, user_tag=user_tag)
