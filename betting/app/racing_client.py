"""Accès à Racing Service par son API, jamais par sa base de données."""

from decimal import Decimal

import httpx
from fastapi import HTTPException, status

from app.config import settings


def _get(path: str) -> dict | None:
    try:
        response = httpx.get(f"{settings.racing_url}{path}", timeout=5)
    except httpx.RequestError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Racing Service unavailable"
        )
    if response.status_code == status.HTTP_404_NOT_FOUND:
        return None
    if response.status_code != status.HTTP_200_OK:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Unexpected response from Racing Service"
        )
    return response.json()["data"]


def get_race_or_404(race_id: int) -> dict:
    race = _get(f"/races/{race_id}")
    if race is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Race {race_id} not found")
    return race


def get_odds_by_horse(race: dict) -> dict[int, Decimal]:
    """Participants d'une course lue par GET /races/{id}, avec leur cote."""
    return {r["horse_id"]: Decimal(r["odds"]) for r in race["registrations"]}
