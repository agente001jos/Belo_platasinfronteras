"""Routes for KIS 1 (Belo Pulso pre-signature shield) & EPAM tx lifecycle."""
from __future__ import annotations

from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.adapters.synthetic_feed import SyntheticFeedAdapter
from backend.agents.orchestrator import PulsoOrchestrator
from backend.api.deps import get_feed, get_ledger, get_orchestrator, get_session_user_tag
from backend.api.pulso_presets import get_pulso_presets
from backend.domain.models import (
    ApproveTxRequest,
    FrictionLevel,
    PulsoEvaluateRequest,
    ReconcileTxRequest,
    TxState,
)
from backend.domain.state_machine import InvalidStateTransitionError, exponential_backoff_seconds

router = APIRouter(prefix="/api", tags=["pulso"])


@router.get("/pulso/presets")
def pulso_presets() -> dict:
    return {"presets": get_pulso_presets()}


@router.post("/pulso/evaluate")
def evaluate_pulso(
    req: PulsoEvaluateRequest,
    user_tag: str = Depends(get_session_user_tag),
    orch: PulsoOrchestrator = Depends(get_orchestrator),
) -> dict:
    ver = orch.evaluate_payment(req, user_tag=user_tag)
    return ver.model_dump(mode="json")


@router.post("/tx/approve")
def approve_tx(
    req: ApproveTxRequest,
    user_tag: str = Depends(get_session_user_tag),
    ledger: LedgerSqliteAdapter = Depends(get_ledger),
    feed: SyntheticFeedAdapter = Depends(get_feed),
) -> dict:
    tx = ledger.get_tx(req.tx_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transacción no encontrada.")
    if tx["user_tag"] != user_tag:
        raise HTTPException(status_code=403, detail="No autorizado para operar esta transacción.")
    if tx["state"] == TxState.CONFIRMADA.value:
        return {
            "tx": tx,
            "idempotent_replay": True,
            "backoff_schedule_s": [],
            "message_es": "Pago ya confirmado previamente (idempotencia activa, 0 doble cobro).",
        }
    if tx["state"] != TxState.PENDIENTE.value:
        raise HTTPException(
            status_code=409,
            detail=f"Estado '{tx['state']}' no admite aprobación directa; concilia si está en 'desconocida'.",
        )

    friction = FrictionLevel(tx["friction"])
    if friction == FrictionLevel.AMBAR and not req.confirmed_identity_mirror:
        raise HTTPException(status_code=409, detail="Fricción ÁMBAR: debes confirmar el espejo de identidad real.")
    if friction == FrictionLevel.ROJO:
        expected = feed.load_feed()["user_profile"]["trusted_cosigner"]["cosign_code_demo"]
        if req.trusted_cosign_code.strip().upper() != expected:
            raise HTTPException(
                status_code=403,
                detail=f"Bóveda 15 min activa: se requiere co-firma del contacto de confianza (código demo: {expected}).",
            )

    amount_usd = Decimal(tx["amount_usd"])
    try:
        if req.simulate_network_timeout:
            schedule = [exponential_backoff_seconds(i) for i in (1, 2, 3, 4)]
            updated = ledger.transition_tx(
                req.tx_id,
                TxState.DESCONOCIDA,
                "gateway_timeout_entered_unknown",
                meta={"backoff_schedule_s": schedule, "policy": "never_blind_retry"},
            )
            return {
                "tx": updated,
                "idempotent_replay": False,
                "backoff_schedule_s": schedule,
                "message_es": "¿Señal lenta en caja o playa? NO vuelvas a escanear el QR. Tu pago quedó en pausa segura ('desconocida') con llave única para evitar doble cobro y sin reclamar Pix ID en soporte.",
            }

        updated = ledger.transition_tx(
            req.tx_id,
            TxState.CONFIRMADA,
            "tx_settled_saga_ok",
            meta={"approved_by_human": True},
            debit_pocket=(tx["source_pocket"], amount_usd),
        )
        return {
            "tx": updated,
            "idempotent_replay": False,
            "backoff_schedule_s": [],
            "message_es": "Pago liquidado con precisión Decimal y registrado en Outbox.",
        }
    except (InvalidStateTransitionError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/tx/reconcile")
def reconcile_tx(
    req: ReconcileTxRequest,
    user_tag: str = Depends(get_session_user_tag),
    ledger: LedgerSqliteAdapter = Depends(get_ledger),
) -> dict:
    tx = ledger.get_tx(req.tx_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transacción no encontrada.")
    if tx["user_tag"] != user_tag:
        raise HTTPException(status_code=403, detail="No autorizado para conciliar esta transacción.")
    if tx["state"] in (TxState.CONFIRMADA.value, TxState.FALLIDA.value):
        return {
            "tx": tx,
            "idempotent_replay": True,
            "message_es": f"Transacción ya conciliada en estado '{tx['state']}'.",
        }
    if tx["state"] != TxState.DESCONOCIDA.value:
        raise HTTPException(
            status_code=409,
            detail=f"Solo transacciones en estado 'desconocida' pueden conciliarse (actual: {tx['state']}).",
        )
    try:
        if req.gateway_outcome == "confirmed":
            updated = ledger.transition_tx(
                req.tx_id,
                TxState.CONFIRMADA,
                "reconciliation_confirmed",
                meta={"source": "gateway_status_query"},
                debit_pocket=(tx["source_pocket"], Decimal(tx["amount_usd"])),
            )
            msg = "Conciliación exitosa: el riel confirmó la liquidación única (0 doble cobro)."
        else:
            updated = ledger.transition_tx(
                req.tx_id,
                TxState.FALLIDA,
                "reconciliation_saga_compensated",
                meta={"source": "gateway_not_found", "refund_needed": False},
            )
            msg = "Conciliación completada: no se debitó en destino. Saga compensada limpiamente."
        return {"tx": updated, "idempotent_replay": False, "message_es": msg}
    except (InvalidStateTransitionError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
