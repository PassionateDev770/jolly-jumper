"""Règles du cycle de vie d'une course.

Module pur : il n'importe ni FastAPI, ni Pydantic, ni SQLAlchemy. Il reçoit des
valeurs simples et renvoie le nouvel état, ou lève RaceStateError.
"""

from collections.abc import Iterable
from enum import StrEnum


class RaceStatus(StrEnum):
    SCHEDULED = "SCHEDULED"
    BETTING_OPEN = "BETTING_OPEN"
    BETTING_CLOSED = "BETTING_CLOSED"
    FINISHED = "FINISHED"
    CANCELLED = "CANCELLED"


# Pour chaque état, les états suivants permis (FINISHED et CANCELLED : terminaux)
ALLOWED_TRANSITIONS: dict[RaceStatus, set[RaceStatus]] = {
    RaceStatus.SCHEDULED: {RaceStatus.BETTING_OPEN, RaceStatus.CANCELLED},
    RaceStatus.BETTING_OPEN: {RaceStatus.BETTING_CLOSED, RaceStatus.CANCELLED},
    RaceStatus.BETTING_CLOSED: {RaceStatus.FINISHED, RaceStatus.CANCELLED},
    RaceStatus.FINISHED: set(),
    RaceStatus.CANCELLED: set(),
}


class RaceStateError(Exception):
    """Règle métier du cycle de vie violée (traduite en 409 par l'API)."""


def _move(status: str, target: RaceStatus) -> RaceStatus:
    if target not in ALLOWED_TRANSITIONS.get(status, set()):
        raise RaceStateError(f"Cannot move race from {status} to {target}")
    return target


def open_betting(status: str) -> RaceStatus:
    return _move(status, RaceStatus.BETTING_OPEN)


def close_betting(status: str) -> RaceStatus:
    return _move(status, RaceStatus.BETTING_CLOSED)


def finish(
    status: str, winner_horse_id: int, participant_ids: Iterable[int]
) -> RaceStatus:
    new_status = _move(status, RaceStatus.FINISHED)
    if winner_horse_id not in set(participant_ids):
        raise RaceStateError(f"Horse {winner_horse_id} is not registered in this race")
    return new_status


def cancel(status: str) -> RaceStatus:
    return _move(status, RaceStatus.CANCELLED)


def ensure_registrations_open(status: str) -> None:
    """Les inscriptions ne sont possibles qu'à l'état SCHEDULED."""
    if status != RaceStatus.SCHEDULED:
        raise RaceStateError(f"Registrations are closed: race is {status}")
