from langchain_core.tools import tool
import httpx
import json
from app.config import settings


@tool
async def geocode(address: str) -> str:
    """Convert a place name to coordinates (longitude, latitude) using Amap API."""
    api_key = settings.AMAP_API_KEY
    if not api_key:
        return json.dumps({
            "address": address,
            "lng": 0.0,
            "lat": 0.0,
            "note": "no API key configured",
        }, ensure_ascii=False)

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://restapi.amap.com/v3/geocode/geo",
                params={"key": api_key, "address": address, "output": "JSON"}
            )
            data = resp.json()
            if data.get("status") == "1" and data.get("geocodes"):
                geo = data["geocodes"][0]
                location = geo.get("location", "0,0")
                lng, lat = location.split(",")
                return json.dumps({
                    "address": address,
                    "lng": float(lng),
                    "lat": float(lat),
                    "formatted": geo.get("formatted_address", address),
                    "source": "geocode",
                }, ensure_ascii=False)

            poi_resp = await client.get(
                "https://restapi.amap.com/v3/place/text",
                params={
                    "key": api_key,
                    "keywords": address,
                    "citylimit": "false",
                    "offset": 1,
                    "page": 1,
                    "output": "JSON",
                    "extensions": "base",
                }
            )
            poi_data = poi_resp.json()
            if poi_data.get("status") == "1" and poi_data.get("pois"):
                poi = poi_data["pois"][0]
                location = poi.get("location", "0,0")
                lng, lat = location.split(",")
                return json.dumps({
                    "address": address,
                    "lng": float(lng),
                    "lat": float(lat),
                    "formatted": poi.get("name", address),
                    "source": "poi_search",
                }, ensure_ascii=False)

            return json.dumps({
                "address": address,
                "error": "geocode failed",
                "geocode_status": data.get("status"),
                "geocode_info": data.get("info"),
                "geocode_infocode": data.get("infocode"),
                "poi_status": poi_data.get("status"),
                "poi_info": poi_data.get("info"),
                "poi_infocode": poi_data.get("infocode"),
            }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "address": address,
            "error": str(e),
        }, ensure_ascii=False)
