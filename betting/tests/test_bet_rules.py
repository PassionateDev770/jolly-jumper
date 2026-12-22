"""Tests des règles des paris : ni PostgreSQL, ni FastAPI, ni Racing Service."""

from decimal import Decimal

import pytest
from app.bet_rules import (
    BetRuleError,
    BetStatus,
    compute_payout,
    ensure_bet_allowed,
    refund,
    settle,
)

PARTICIPANTS = [1, 2, 3]
BALANCE = Decimal("1000.00")


def test_bet_on_participant_of_open_race_is_allowed():
    ensure_bet_allowed("BETTING_OPEN", 2, PARTICIPANTS, Decimal("10"), BALANCE)


@pytest.mark.parametrize(
    "race_status", ["SCHEDULED", "BETTING_CLOSED", "FINISHED", "CANCELLED"]
)
def test_bet_is_refused_when_betting_is_not_open(race_status):
    with pytest.raises(BetRuleError):
        ensure_bet_allowed(race_status, 2, PARTICIPANTS, Decimal("10"), BALANCE)


def test_bet_on_horse_not_running_is_refused():
    with pytest.raises(BetRuleError):
        ensure_bet_allowed("BETTING_OPEN", 99, PARTICIPANTS, Decimal("10"), BALANCE)


@pytest.mark.parametrize("stake", [Decimal("0"), Decimal("-5")])
def test_stake_not_strictly_positive_is_refused(stake):
    with pytest.raises(BetRuleError):
        ensure_bet_allowed("BETTING_OPEN", 2, PARTICIPANTS, stake, BALANCE)


def test_stake_above_balance_is_refused():
    with pytest.raises(BetRuleError):
        ensure_bet_allowed("BETTING_OPEN", 2, PARTICIPANTS, Decimal("1000.01"), BALANCE)


def test_stake_equal_to_balance_is_allowed():
    ensure_bet_allowed("BETTING_OPEN", 2, PARTICIPANTS, BALANCE, BALANCE)


def test_payout_is_stake_times_odds():
    assert compute_payout(Decimal("10.00"), Decimal("2.55")) == Decimal("25.50")


def test_payout_is_rounded_down_to_the_cent():
    assert compute_payout(Decimal("3.33"), Decimal("2.55")) == Decimal("8.49")


def test_bet_on_winner_is_won():
    assert settle(BetStatus.PLACED, horse_id=2, winner_horse_id=2) == BetStatus.WON


def test_bet_on_other_horse_is_lost():
    assert settle(BetStatus.PLACED, horse_id=1, winner_horse_id=2) == BetStatus.LOST


def test_placed_bet_is_refunded():
    assert refund(BetStatus.PLACED) == BetStatus.REFUNDED


@pytest.mark.parametrize("status", [BetStatus.WON, BetStatus.LOST, BetStatus.REFUNDED])
def test_settled_bet_cannot_be_settled_again(status):
    with pytest.raises(BetRuleError):
        settle(status, horse_id=2, winner_horse_id=2)


@pytest.mark.parametrize("status", [BetStatus.WON, BetStatus.LOST, BetStatus.REFUNDED])
def test_settled_bet_cannot_be_refunded(status):
    with pytest.raises(BetRuleError):
        refund(status)
