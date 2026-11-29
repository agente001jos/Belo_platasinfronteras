"""Tests for EPAM FSM transitions, atomic idempotency, timeout & reconciliation."""
from decimal import Decimal
from pathlib import Path
import pytest

from backend.adapters.ledger_sqlite import LedgerSqliteAdapter
from backend.domain.models import TxState
from backend.domain.state_machine import (
    InvalidStateTransitionError,
    assert_transition,
    exponential_backoff_seconds,
)


def test_fsm_blocks_illegal_transitions() -> None:
    assert assert_transition(TxState.PENDIENTE, TxState.DESCONOCIDA) == TxState.DESCONOCIDA
    assert assert_transition(TxState.DESCONOCIDA, TxState.CONFIRMADA) == TxState.CONFIRMADA
    with pytest.raises(InvalidStateTransitionError):
        assert_transition(TxState.CONFIRMADA, TxState.CANCELADA)


def test_backoff_schedule_grows_bounded() -> None:
    b1 = exponential_backoff_seconds(1)
    b4 = exponential_backoff_seconds(4)
    assert 1.0 <= b1 <= 1.25
    assert 8.0 <= b4 <= 10.0


def test_sqlite_ledger_idempotency_and_timeout_reconcile(tmp_path: Path) -> None:
    ledger = LedgerSqliteAdapter(db_path=tmp_path / "test_ledger.db")
    start_bal = ledger.get_pocket_balance("wallet_main")

    row1, dup1 = ledger.create_or_get_tx(
        tx_id="tx_001",
        idempotency_key="idem_unique_01",
        trace_id="trc_001",
        user_tag="$santi.latam",
        kind="pulso_payment",
        recipient="Cafe",
        currency="USD",
        amount_local=Decimal("10.00"),
        amount_usd=Decimal("10.00"),
        source_pocket="wallet_main",
        friction="VERDE",
        initial_state=TxState.PENDIENTE,
        payload={"demo": True},
    )
    row2, dup2 = ledger.create_or_get_tx(
        tx_id="tx_002_ignored",
        idempotency_key="idem_unique_01",
        trace_id="trc_002",
        user_tag="$santi.latam",
        kind="pulso_payment",
        recipient="Cafe",
        currency="USD",
        amount_local=Decimal("10.00"),
        amount_usd=Decimal("10.00"),
        source_pocket="wallet_main",
        friction="VERDE",
        initial_state=TxState.PENDIENTE,
        payload={"demo": True},
    )
    assert dup1 is False
    assert dup2 is True
    assert row1["tx_id"] == row2["tx_id"] == "tx_001"

    # Simulate timeout -> desconocida -> reconcile confirmed (single debit!)
    unk = ledger.transition_tx("tx_001", TxState.DESCONOCIDA, "timeout")
    assert unk["state"] == "desconocida"
    assert ledger.get_pocket_balance("wallet_main") == start_bal

    done = ledger.transition_tx(
        "tx_001",
        TxState.CONFIRMADA,
        "reconciled",
        debit_pocket=("wallet_main", Decimal("10.00")),
    )
    assert done["state"] == "confirmada"
    assert ledger.get_pocket_balance("wallet_main") == start_bal - Decimal("10.00")
    assert len(ledger.recent_outbox(10)) >= 3
