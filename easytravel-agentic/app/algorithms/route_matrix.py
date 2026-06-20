"""Route matrix builders for optimizer planners."""

from __future__ import annotations

import json
import math
import asyncio
from typing import Any

from app.config import settings
from app.tools.routing import get_route


UNREACHABLE_MINUTES = 10_000


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    val = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(val), math.sqrt(1 - val))


async def build_route_matrix(pois: list[dict[str, Any]], destination: str) -> dict[str, Any]:
    """Build an asymmetric Amap travel-time matrix for all POI pairs."""
    if not settings.AMAP_API_KEY:
        raise RuntimeError("AMAP_API_KEY is required for OptimizerPlanner route matrices")

    n = len(pois)
    durations = [[0 if i == j else UNREACHABLE_MINUTES for j in range(n)] for i in range(n)]
    distances = [[0.0 if i == j else 0.0 for j in range(n)] for i in range(n)]

    for i, origin in enumerate(pois):
        for j, target in enumerate(pois):
            if i == j:
                continue
            raw = await get_route.ainvoke({
                "origin": f"{destination} {origin['name']}",
                "destination": f"{destination} {target['name']}",
            })
            data = json.loads(raw)
            minutes = int(data.get("duration_min") or 0)
            distance = float(data.get("distance_km") or 0.0)
            if minutes <= 0 or data.get("error"):
                minutes = UNREACHABLE_MINUTES
            durations[i][j] = minutes
            distances[i][j] = distance
            await asyncio.sleep(settings.AMAP_GEOCODE_INTERVAL_SECONDS)

    return {
        "mode": "driving",
        "coord_type": "GCJ-02",
        "durations": durations,
        "distances": distances,
        "poi_ids": [p["id"] for p in pois],
    }
