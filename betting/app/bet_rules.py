"""Règles métier des paris.

Module pur : il n'importe ni FastAPI, ni Pydantic, ni SQLAlchemy. Il reçoit des
valeurs simples et renvoie un résultat, ou lève BetRuleError.
"""

from collections.abc import Iterable
from decimal import ROUND_DOWN, Decimal
from enum import StrEnum

# Convention : crédits à deux décimales, jamais de float
CENT = Decimal("0.01")
INITIAL_BALANCE = Decimal("1000.00")

# État d'une course, tel que Racing Service le publie
RACE_BETTING_OPEN = "BETTING_OPEN"


class BetStatus(StrEnum):
    PLACED = "PLACED"
    WON = "WON"
    LOST = "LOST"
    REFUNDED = "REFUNDED"


# Pour chaque état, les états suivants permis (WON, LOST, REFUNDED : terminaux)
ALLOWED_TRANSITIONS: dict[BetStatus, set[BetStatus]] = {
    BetStatus.PLACED: {BetStatus.WON, BetStatus.LOST, BetStatus.REFUNDED},
    BetStatus.WON: set(),
    BetStatus.LOST: set(),
    BetStatus.REFUNDED: set(),
}


class BetRuleError(Exception):
    """Règle métier des paris violée (traduite en 409 par l'API)."""


def ensure_bet_allowed(
    race_status: str,
    horse_id: int,
    participant_ids: Iterable[int],
    stake: Decimal,
    balance: Decimal,
) -> None:
    """Vérifie qu'un pari peut être enregistré, avant toute modification."""
    if race_status != RACE_BETTING_OPEN:
        raise BetRuleError(
            f"Bets are accepted only while betting is open (race is {race_status})"
        )
    if horse_id not in set(participant_ids):
        raise BetRuleError(f"Horse {horse_id} does not run in this race")
    if stake <= 0:
        raise BetRuleError("Stake must be strictly positive")
    if stake > balance:
        raise BetRuleError(f"Stake {stake} exceeds balance {balance}")


def compute_payout(stake: Decimal, odds: Decimal) -> Decimal:
    """Gain d'un pari gagnant : mise x cote, arrondi au centième inférieur."""
    return (stake * odds).quantize(CENT, rounding=ROUND_DOWN)


def _move(status: str, target: BetStatus) -> BetStatus:
    if target not in ALLOWED_TRANSITIONS.get(status, set()):
        raise BetRuleError(f"Cannot move bet from {status} to {target}")
    return target


def settle(status: str, horse_id: int, winner_horse_id: int) -> BetStatus:
    """Règlement après une course terminée : WON ou LOST, une seule fois."""
    target = BetStatus.WON if horse_id == winner_horse_id else BetStatus.LOST
    return _move(status, target)


def refund(status: str) -> BetStatus:
    """Remboursement après une course annulée, une seule fois."""
    return _move(status, BetStatus.REFUNDED)
