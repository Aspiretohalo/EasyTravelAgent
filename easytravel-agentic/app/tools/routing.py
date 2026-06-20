from langchain_core.tools import tool
import httpx
from app.config import settings


@tool
async def get_route(origin: str, destination: str) -> str:
    """Calculate travel distance and time between two locations using Amap routing API."""
    api_key = settings.AMAP_API_KEY
    if not api_key:
        return (
            f'{{"origin": "{origin}", "destination": "{destination}", '
            f'"distance_km": 0, "duration_min": 0, "note": "no API key"}}'
        )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Geocode both locations first
            resp1 = await client.get(
                "https://restapi.amap.com/v3/geocode/geo",
                params={"key": api_key, "address": origin}
            )
            resp2 = await client.get(
                "https://restapi.amap.com/v3/geocode/geo",
                params={"key": api_key, "address": destination}
            )

            if resp1.json().get("geocodes") and resp2.json().get("geocodes"):
                o_loc = resp1.json()["geocodes"][0]["location"]
                d_loc = resp2.json()["geocodes"][0]["location"]

                # Get driving route
                resp = await client.get(
                    "https://restapi.amap.com/v3/direction/driving",
                    params={
                        "key": api_key,
                        "origin": o_loc,
                        "destination": d_loc,
                        "extensions": "base"
                    }
                )
                data = resp.json()
                if data.get("route") and data["route"].get("paths"):
                    path = data["route"]["paths"][0]
                    distance_km = float(path["distance"]) / 1000
                    duration_min = int(float(path["duration"]) / 60)
                    return (
                        f'{{"origin": "{origin}", "destination": "{destination}", '
                        f'"distance_km": {distance_km:.1f}, "duration_min": {duration_min}}}'
                    )

            return f'{{"origin": "{origin}", "destination": "{destination}", "error": "routing failed"}}'
    except Exception as e:
        return f'{{"origin": "{origin}", "destination": "{destination}", "error": "{str(e)}"}}'
