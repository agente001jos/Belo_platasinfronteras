"""Explicit EPAM transactional finite state machine & backoff calculator."""
from __future__ import annotations

import random
from backend.domain.models import TxState

ALLOWED_TRANSITIONS: dict[TxState, set[TxState]] = {
    TxState.CREADA: {TxState.PENDIENTE, TxState.CANCELADA},
    TxState.PENDIENTE: {
        TxState.CONFIRMADA,
        TxState.CANCELADA,
        TxState.FALLIDA,
        TxState.DESCONOCIDA,
    },
    TxState.DESCONOCIDA: {
        TxState.CONFIRMADA,
        TxState.FALLIDA,
        TxState.CANCELADA,
    },
    TxState.CONFIRMADA: set(),
    TxState.CANCELADA: set(),
    TxState.FALLIDA: set(),
}


class InvalidStateTransitionError(ValueError):
    """Raised when an operation violates the EPAM payment state graph."""


def assert_transition(current: TxState, target: TxState) -> TxState:
    """Validate an explicit state transition; never jump silently."""
    if current == target:
        return target
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise InvalidStateTransitionError(
            f"Transición inválida: {current.value} -> {target.value}"
        )
    return target


def exponential_backoff_seconds(
    attempt: int,
    base: float = 1.0,
    cap: float = 8.0,
    rng: random.Random | None = None,
) -> float:
    """EPAM backoff schedule 1s -> 2s -> 4s -> 8s with bounded jitter."""
    raw = min(cap, base * (2 ** max(0, attempt - 1)))
    generator = rng if rng is not None else random
    jitter = generator.uniform(0.0, 0.25 * raw)
    return round(raw + jitter, 3)
