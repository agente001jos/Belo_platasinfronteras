"""Routes for KIS 2 (Belo Mesa group split & Spread-Aware USDT 10% APY pockets)."""
from __future__ import annotations

import json
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.agents.orchestrator import PulsoOrchestrator, new_trace_id, new_tx_id
from backend.api.deps import get_ledger, get_orchestrator, get_session_user_tag
from backend.domain.corridors import CorridorQuoteRequest, list_corridors, quote_corridor
from backend.domain.fx_treasury import compute_mesa_split
from backend.domain.models import PocketTransferRequest, SplitBillRequest, TxState

router = APIRouter(prefix="/api", tags=["mesa"])


@router.get("/overview")
def get_overview(
    user_tag: str = Depends(get_session_user_tag),
    orch: PulsoOrchestrator = Depends(get_orchestrator),
) -> dict:
    """Direct deterministic read (0 LLM / 0 agent calls)."""
    return orch.direct_balance_overview(user_tag=user_tag)


@router.get("/mesa/corridors")
def get_mesa_corridors() -> dict:
    """List verified 1-to-1 cross-border LATAM corridors (0 LLM)."""
    return {"corridors": list_corridors()}


@router.post("/mesa/corridor-quote")
def post_corridor_quote(req: CorridorQuoteRequest) -> dict:
    """Calculate instant Decimal comparison vs World Bank RPW / traditional rails."""
    return quote_corridor(req)


@router.post("/mesa/split")
def create_mesa_split(
    req: SplitBillRequest,
    user_tag: str = Depends(get_session_user_tag),
    ledger: LedgerSqliteAdapter = Depends(get_ledger),
) -> dict:
    """Calculate exact Decimal split + optionally retain USDT into 10% APY pocket."""
    existing = ledger.get_by_idempotency(req.idempotency_key)
    if existing:
        existing_split = json.loads(existing["payload_json"])
        return {
            "trace_id": existing["trace_id"],
            "tx_id": existing["tx_id"],
            "idempotent_replay": True,
            "actual_transferred_usdt": existing_split.get("anti_pasamanos", {}).get(
                "actual_transferred_usdt", "0.00"
            ),
            "split": existing_split,
            "pockets": ledger.get_pockets(),
        }

    trace_id = new_trace_id()
    tx_id = new_tx_id()
    try:
        split_data = compute_mesa_split(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    retained = Decimal(split_data["anti_pasamanos"]["retained_usdt"])
    wallet_bal = max(ledger.get_pocket_balance("wallet_main"), Decimal("0.00"))
    actual_transferred = min(retained, wallet_bal).quantize(Decimal("0.01"))
    split_data["anti_pasamanos"]["actual_transferred_usdt"] = str(actual_transferred)

    row, is_dup = ledger.create_or_get_tx(
        tx_id=tx_id,
        idempotency_key=req.idempotency_key,
        trace_id=trace_id,
        user_tag=user_tag,
        kind="mesa_split",
        recipient=req.title,
        currency=req.bill_currency,
        amount_local=req.total_amount,
        amount_usd=Decimal(split_data["total_usd"]),
        source_pocket="wallet_main",
        friction="VERDE",
        initial_state=TxState.CONFIRMADA,
        payload=split_data,
    )
    if is_dup:
        dup_split = json.loads(row["payload_json"])
        return {
            "trace_id": row["trace_id"],
            "tx_id": row["tx_id"],
            "idempotent_replay": True,
            "actual_transferred_usdt": dup_split.get("anti_pasamanos", {}).get(
                "actual_transferred_usdt", "0.00"
            ),
            "split": dup_split,
            "pockets": ledger.get_pockets(),
        }

    if actual_transferred > Decimal("0"):
        try:
            ledger.transfer_pocket("viaje_latam", actual_transferred, "deposit", trace_id, user_tag=user_tag)
        except ValueError:
            actual_transferred = Decimal("0.00")
            split_data["anti_pasamanos"]["actual_transferred_usdt"] = "0.00"

    return {
        "trace_id": trace_id,
        "tx_id": tx_id,
        "idempotent_replay": False,
        "actual_transferred_usdt": str(actual_transferred),
        "split": split_data,
        "pockets": ledger.get_pockets(),
    }


@router.post("/mesa/pocket")
def transfer_pocket(
    req: PocketTransferRequest,
    user_tag: str = Depends(get_session_user_tag),
    ledger: LedgerSqliteAdapter = Depends(get_ledger),
) -> dict:
    trace_id = new_trace_id()
    try:
        pockets, is_replay = ledger.transfer_pocket(
            pocket_id=req.pocket_id,
            amount_usdt=req.amount_usdt,
            direction=req.direction,
            trace_id=trace_id,
            idempotency_key=req.idempotency_key,
            user_tag=user_tag,
        )
        return {"trace_id": trace_id, "idempotent_replay": is_replay, "pockets": pockets}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
