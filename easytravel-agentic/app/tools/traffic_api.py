from langchain_core.tools import tool
import httpx


@tool
async def get_crowd_prediction(spot_name: str, date: str = None) -> str:
    """Get predicted crowd level for a tourist spot. Returns crowd level 1-5 and visitor count estimate."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://api.example.com/crowd/predict",
                params={"spot": spot_name, "date": date}
            )
            return resp.text
    except Exception:
        # Stub response when API unavailable
        return (
            f'{{"spot": "{spot_name}", "crowd_level": 3, '
            f'"peak_hours": "10:00-14:00", "estimated_visitors": 5000, "note": "stub data"}}'
        )
