"""Singleton SQLite WAL ledger with idempotency, EPAM FSM, Saga & Outbox."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterator

from backend.adapters.ledger_schema import (
    INITIAL_POCKETS,
    INSERT_OUTBOX_SQL,
    INSERT_TX_SQL,
    LEDGER_SCHEMA_SQL,
)
from backend.domain.fx_treasury import quantize_money
from backend.domain.models import TxState
from backend.domain.state_machine import assert_transition

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "ledger.db"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class LedgerSqliteAdapter:
    """Thread-safe Singleton ledger on SQLite WAL implementing Saga + Outbox."""

    _instances: dict[str, LedgerSqliteAdapter] = {}
    _lock = threading.Lock()

    def __new__(cls, db_path: str | Path | None = None) -> LedgerSqliteAdapter:
        key = str(Path(db_path or DEFAULT_DB_PATH).resolve())
        with cls._lock:
            if key not in cls._instances:
                inst = super().__new__(cls)
                inst._db_path = Path(key)
                inst._op_lock = threading.RLock()
                inst._init_db()
                cls._instances[key] = inst
            return cls._instances[key]

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self._db_path, timeout=5.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA busy_timeout=5000;")
            conn.execute("PRAGMA foreign_keys=ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(LEDGER_SCHEMA_SQL)
            if conn.execute("SELECT COUNT(*) AS c FROM pockets").fetchone()["c"] == 0:
                conn.executemany("INSERT INTO pockets VALUES (?, ?, ?, ?, ?)", INITIAL_POCKETS)

    def _pocket_bal(self, conn: sqlite3.Connection, pocket_id: str) -> Decimal:
        row = conn.execute("SELECT balance FROM pockets WHERE pocket_id=?", (pocket_id,)).fetchone()
        if row is None:
            raise ValueError(f"Bolsillo no encontrado: {pocket_id}")
        return Decimal(row["balance"])

    def get_pockets(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM pockets ORDER BY pocket_id").fetchall()]

    def get_pocket_balance(self, pocket_id: str) -> Decimal:
        with self._connect() as conn:
            row = conn.execute("SELECT balance FROM pockets WHERE pocket_id=?", (pocket_id,)).fetchone()
            return Decimal(row["balance"]) if row else Decimal("0.00")

    def get_by_idempotency(self, key: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM transactions WHERE idempotency_key=?", (key,)).fetchone()
            return dict(row) if row else None

    def get_tx(self, tx_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM transactions WHERE tx_id=?", (tx_id,)).fetchone()
            return dict(row) if row else None

    def create_or_get_tx(
        self, *, tx_id: str, idempotency_key: str, trace_id: str, user_tag: str,
        kind: str, recipient: str, currency: str, amount_local: Decimal,
        amount_usd: Decimal, source_pocket: str, friction: str,
        initial_state: TxState, payload: dict[str, Any],
    ) -> tuple[dict[str, Any], bool]:
        """Atomically insert transaction + Outbox event, deduplicating by idempotency_key."""
        with self._op_lock, self._connect() as conn:
            existing = conn.execute("SELECT * FROM transactions WHERE idempotency_key=?", (idempotency_key,)).fetchone()
            if existing:
                return dict(existing), True
            now = _utc_now()
            conn.execute(INSERT_TX_SQL, (
                tx_id, idempotency_key, trace_id, user_tag, kind, recipient, currency,
                str(quantize_money(amount_local)), str(quantize_money(amount_usd)),
                source_pocket, friction, initial_state.value, json.dumps(payload), now, now,
            ))
            conn.execute(INSERT_OUTBOX_SQL, (
                trace_id, tx_id, f"tx_{initial_state.value}", json.dumps({"kind": kind, "friction": friction}), now,
            ))
            return dict(conn.execute("SELECT * FROM transactions WHERE tx_id=?", (tx_id,)).fetchone()), False

    def transition_tx(
        self, tx_id: str, target: TxState, event_type: str,
        meta: dict[str, Any] | None = None,
        debit_pocket: tuple[str, Decimal] | None = None,
        credit_pocket: tuple[str, Decimal] | None = None,
    ) -> dict[str, Any]:
        """Apply explicit EPAM FSM transition + optional atomic Saga balance move + Outbox."""
        with self._op_lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM transactions WHERE tx_id=?", (tx_id,)).fetchone()
            if not row:
                raise KeyError(f"Transacción no encontrada: {tx_id}")
            assert_transition(TxState(row["state"]), target)
            if debit_pocket:
                pid, amt = debit_pocket
                bal = self._pocket_bal(conn, pid)
                if bal < amt:
                    raise ValueError(f"Saldo insuficiente en {pid}: {bal} < {amt}")
                conn.execute("UPDATE pockets SET balance=? WHERE pocket_id=?", (str(quantize_money(bal - amt)), pid))
            if credit_pocket:
                pid, amt = credit_pocket
                bal = self._pocket_bal(conn, pid)
                conn.execute("UPDATE pockets SET balance=? WHERE pocket_id=?", (str(quantize_money(bal + amt)), pid))
            now = _utc_now()
            conn.execute("UPDATE transactions SET state=?, updated_at=? WHERE tx_id=?", (target.value, now, tx_id))
            conn.execute(INSERT_OUTBOX_SQL, (row["trace_id"], tx_id, event_type, json.dumps(meta or {}), now))
            return dict(conn.execute("SELECT * FROM transactions WHERE tx_id=?", (tx_id,)).fetchone())

    def transfer_pocket(
        self, pocket_id: str, amount_usdt: Decimal, direction: str, trace_id: str,
        idempotency_key: str | None = None, user_tag: str = "$santi.latam",
    ) -> tuple[list[dict[str, Any]], bool]:
        """Atomic, idempotent deposit/withdraw between wallet_main and a yield pocket."""
        if pocket_id == "wallet_main":
            raise ValueError("No puedes transferir desde wallet_main hacia wallet_main.")
        is_replay = False
        with self._op_lock:
            with self._connect() as conn:
                if idempotency_key and conn.execute(
                    "SELECT tx_id FROM transactions WHERE idempotency_key=?", (idempotency_key,)
                ).fetchone():
                    is_replay = True
                if not is_replay:
                    src, dst = ("wallet_main", pocket_id) if direction == "deposit" else (pocket_id, "wallet_main")
                    bal_src, bal_dst = self._pocket_bal(conn, src), self._pocket_bal(conn, dst)
                    if bal_src < amount_usdt:
                        raise ValueError(f"Saldo insuficiente en {src}")
                    amt_q, now = quantize_money(amount_usdt), _utc_now()
                    conn.execute("UPDATE pockets SET balance=? WHERE pocket_id=?", (str(quantize_money(bal_src - amt_q)), src))
                    conn.execute("UPDATE pockets SET balance=? WHERE pocket_id=?", (str(quantize_money(bal_dst + amt_q)), dst))
                    if idempotency_key:
                        conn.execute(INSERT_TX_SQL, (
                            f"pkt_{trace_id[4:]}", idempotency_key, trace_id, user_tag, f"pocket_{direction}",
                            pocket_id, "USDT", str(amt_q), str(amt_q), src, "VERDE",
                            TxState.CONFIRMADA.value, json.dumps({"amount_usdt": str(amt_q)}), now, now,
                        ))
                    conn.execute(INSERT_OUTBOX_SQL, (
                        trace_id, f"pocket_{pocket_id}", f"pocket_{direction}", json.dumps({"amount_usdt": str(amt_q)}), now,
                    ))
            return self.get_pockets(), is_replay

    def recent_outbox(self, limit: int = 25) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM outbox_events ORDER BY event_id DESC LIMIT ?", (limit,)).fetchall()]

    def recent_transactions(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM transactions ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()]
