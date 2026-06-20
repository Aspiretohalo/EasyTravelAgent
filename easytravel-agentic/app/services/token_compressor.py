import re
import json


def compress_realtime_data(raw_text: str) -> dict[str, str | None]:
    """Extract high-density fields from raw web search/scrape results.

    Reduces token usage by keeping only structured key-value pairs rather
    than passing full raw HTML or search snippets through the LLM context.
    """
    fields: dict[str, str | None] = {
        "spot_name": None,
        "lng": None,
        "lat": None,
        "ticket_price": None,
        "ticket_validity": None,
        "opening_hours": None,
        "peak_crowd": None,
    }

    # Try to extract JSON if present
    try:
        json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            fields.update({k: v for k, v in data.items() if k in fields})
    except (json.JSONDecodeError, AttributeError):
        pass

    # Regex extraction patterns
    price_match = re.search(r'(?:门票|票价|ticket).*?(\d+)', raw_text)
    if price_match:
        fields["ticket_price"] = f"\u00a5{price_match.group(1)}"

    time_match = re.search(r'(\d{1,2}:\d{2})\s*[-\u2013\u5230\u81f3]\s*(\d{1,2}:\d{2})', raw_text)
    if time_match:
        fields["opening_hours"] = f"{time_match.group(1)}-{time_match.group(2)}"

    return fields
