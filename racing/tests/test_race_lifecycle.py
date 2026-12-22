"""Tests du cycle de vie d'une course : ni PostgreSQL, ni FastAPI."""

import pytest
from app.race_lifecycle import (
    RaceStateError,
    RaceStatus,
    cancel,
    close_betting,
    ensure_registrations_open,
    finish,
    open_betting,
)

PARTICIPANTS = [1, 2, 3]


# 1. Cycle complet
def test_full_cycle_with_registered_winner_ends_finished():
    status = open_betting(RaceStatus.SCHEDULED)
    status = close_betting(status)
    status = finish(status, winner_horse_id=2, participant_ids=PARTICIPANTS)
    assert status == RaceStatus.FINISHED


# 2. Seconde ouverture des paris
def test_opening_betting_twice_is_refused():
    with pytest.raises(RaceStateError):
        open_betting(RaceStatus.BETTING_OPEN)


# 3. Fermeture sans ouverture
def test_closing_betting_when_not_open_is_refused():
    with pytest.raises(RaceStateError):
        close_betting(RaceStatus.SCHEDULED)


# 4. Résultat avant la fermeture
def test_recording_winner_before_betting_closed_is_refused():
    with pytest.raises(RaceStateError):
        finish(RaceStatus.BETTING_OPEN, winner_horse_id=2, participant_ids=PARTICIPANTS)


# 5. Gagnant non inscrit
def test_unregistered_winner_is_refused():
    with pytest.raises(RaceStateError):
        finish(
            RaceStatus.BETTING_CLOSED, winner_horse_id=99, participant_ids=PARTICIPANTS
        )


# 6. Inscription après ouverture des paris
def test_registration_is_refused_once_betting_is_open():
    with pytest.raises(RaceStateError):
        ensure_registrations_open(RaceStatus.BETTING_OPEN)


# 7. Annulation possible avant la fin
@pytest.mark.parametrize(
    "status",
    [RaceStatus.SCHEDULED, RaceStatus.BETTING_OPEN, RaceStatus.BETTING_CLOSED],
)
def test_cancelling_unfinished_race_is_allowed(status):
    assert cancel(status) == RaceStatus.CANCELLED


# 8. Annulation d'une course terminée
def test_cancelling_finished_race_is_refused():
    with pytest.raises(RaceStateError):
        cancel(RaceStatus.FINISHED)


# 9. Aucune transition depuis CANCELLED
@pytest.mark.parametrize(
    "transition",
    [
        open_betting,
        close_betting,
        lambda status: finish(status, winner_horse_id=2, participant_ids=PARTICIPANTS),
        cancel,
    ],
    ids=["open_betting", "close_betting", "finish", "cancel"],
)
def test_no_transition_is_possible_from_cancelled(transition):
    with pytest.raises(RaceStateError):
        transition(RaceStatus.CANCELLED)
