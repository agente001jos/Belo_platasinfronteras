"""SQLite WAL schema DDL, SQL statements, and default pocket seed."""
from __future__ import annotations

LEDGER_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pockets (
    pocket_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    currency TEXT NOT NULL,
    balance TEXT NOT NULL,
    apy_pct TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
    tx_id TEXT PRIMARY KEY,
    idempotency_key TEXT UNIQUE NOT NULL,
    trace_id TEXT NOT NULL,
    user_tag TEXT NOT NULL,
    kind TEXT NOT NULL,
    recipient TEXT NOT NULL,
    currency TEXT NOT NULL,
    amount_local TEXT NOT NULL,
    amount_usd TEXT NOT NULL,
    source_pocket TEXT NOT NULL,
    friction TEXT NOT NULL,
    state TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    trace_id TEXT NOT NULL,
    tx_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

INSERT_TX_SQL = "INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
INSERT_OUTBOX_SQL = (
    "INSERT INTO outbox_events (trace_id, tx_id, event_type, payload_json, created_at) "
    "VALUES (?, ?, ?, ?, ?)"
)

INITIAL_POCKETS = [
    ("wallet_main", "Billetera Principal USD/USDT", "USDT", "1420.50", "0.00"),
    ("usdt_yield_10", "Bolsillo Ahorro USDT 10% APY", "USDT", "2650.00", "10.00"),
    ("viaje_latam", "Viaje LATAM · Anti-Pasamanos", "USDT", "480.00", "10.00"),
]
