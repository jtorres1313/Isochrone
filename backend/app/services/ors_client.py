"""OpenRouteService API client with disk-based response caching."""

import hashlib
import json
import os
from pathlib import Path

import httpx

from app.config import settings

CACHE_DIR = Path(__file__).parent.parent.parent / ".ors_cache"
CACHE_DIR.mkdir(exist_ok=True)


def _cache_key(source: tuple[float, float], destinations: list[tuple[float, float]]) -> str:
    payload = json.dumps({"src": source, "dsts": destinations}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _read_cache(key: str) -> list[float | None] | None:
    path = CACHE_DIR / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    return None


def _write_cache(key: str, data: list[float | None]) -> None:
    path = CACHE_DIR / f"{key}.json"
    path.write_text(json.dumps(data))


def get_drive_times(
    source: tuple[float, float],
    destinations: list[tuple[float, float]],
) -> list[float | None]:
    """Return drive times in minutes from source to each destination.

    source and destinations are (lng, lat) tuples (ORS convention).
    Returns None for any destination that could not be routed.
    """
    if not destinations:
        return []

    key = _cache_key(source, destinations)
    cached = _read_cache(key)
    if cached is not None:
        return cached

    if not settings.ors_api_key:
        # No key configured — return None for all so the app still loads
        return [None] * len(destinations)

    locations = [list(source)] + [list(d) for d in destinations]
    payload = {
        "locations": locations,
        "metrics": ["duration"],
        "sources": [0],
        "destinations": list(range(1, len(locations))),
        "units": "km",
    }

    try:
        response = httpx.post(
            f"{settings.ors_base_url}/v2/matrix/driving-car",
            headers={
                "Authorization": settings.ors_api_key,
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=15.0,
        )
        response.raise_for_status()
        data = response.json()
        # durations[0] is the row for our single source
        raw = data["durations"][0]
        # Convert seconds to minutes, None if ORS returns null
        times = [round(v / 60, 1) if v is not None else None for v in raw]
    except Exception:
        times = [None] * len(destinations)

    _write_cache(key, times)
    return times
