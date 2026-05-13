"""Gemini AI client for recommendations and itinerary generation.

No Flask imports — reads config directly from os.environ so this module
stays Flask-free (Invariant #6).
"""

import json
import os

_MONTHS = ["January", "February", "March", "April", "May", "June",
           "July", "August", "September", "October", "November", "December"]


class GeminiError(Exception):
    pass


def _month_name(month: int) -> str:
    return _MONTHS[max(0, min(11, month - 1))]


def _fmt(lst, fallback="no preference") -> str:
    if not lst:
        return fallback
    return ", ".join(str(x).replace("-", " ") for x in lst)


def _parse_json(text: str):
    """Parse JSON from response text, stripping markdown fences if present."""
    text = text.strip()
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1].lstrip("json").strip() if len(parts) > 1 else text
    return json.loads(text)


def _get_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise GeminiError("GEMINI_API_KEY environment variable is not set.")
    from google import genai
    return genai.Client(api_key=api_key)


def get_ai_recommendations(answers: dict) -> list[dict]:
    """
    Call Gemini and return a list of 6 destination dicts.
    Raises GeminiError on any failure.
    """
    model = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
    client = _get_client()

    raw_styles = answers.get("travel_style", [])
    if isinstance(raw_styles, str):
        raw_styles = [raw_styles]

    prompt = f"""You are an expert travel advisor. Based on the traveller profile below, recommend exactly 6 European destinations. Be specific and creative — look beyond the obvious capitals when the preferences suit it.

TRAVELLER PROFILE:
- Flying from: {answers.get("origin", "unknown")}
- Trip duration: {answers.get("days", 7)} days in {_month_name(answers.get("month", 6))}
- Budget: €{answers.get("budget", 1500)} per person — group of {answers.get("travellers", 1)} ({answers.get("group_type", "solo")})
- Accommodation: {answers.get("accommodation", "hotel")}

TRAVEL STYLE:
- Style(s): {_fmt(raw_styles, "open to anything")}
- Pace: {answers.get("pace", "balanced")}
- Getting around: {_fmt(answers.get("transport", []), "no preference")}

PREFERENCES:
- Interests & activities: {_fmt(answers.get("interests", []))}
- Food: {_fmt(answers.get("food", []))}
- Climate preference: {_fmt(answers.get("climate", []))}
- Trip vibe: {_fmt(answers.get("vibe", []))}

Return a JSON array of EXACTLY 6 objects. Every object must include ALL of these fields:
- "id": url-safe slug, lowercase with hyphens (e.g. "san-sebastian", "lake-como")
- "name": city or region name
- "country": country name
- "match_pct": integer 0–100 reflecting how well this destination matches the full profile above
- "badge": exactly one of "Classic", "Trending", or "Hidden Gem"
- "description": exactly 2 engaging sentences describing what makes this destination special
- "daily_cost": integer, estimated euros per person per day (food + activities, excluding accommodation)
- "hotel_cost": integer, estimated euros per person per night for mid-range accommodation
- "estimated_total": integer, estimated total trip cost in euros for the whole group ({answers.get("travellers", 1)} people, {answers.get("days", 7)} days)
- "travel_styles": array of applicable styles from ["beach", "city", "nature", "culture", "adventure"]
- "why": one specific sentence explaining why this destination matches these exact preferences

Sort by match_pct descending. Return only the JSON array — no markdown, no explanation."""

    try:
        from google.genai import types
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                max_output_tokens=4096,
                temperature=0.8,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        data = _parse_json(response.text)
    except GeminiError:
        raise
    except Exception as e:
        raise GeminiError(f"Gemini API call failed: {e}") from e

    if not isinstance(data, list) or len(data) < 3:
        raise GeminiError(f"Expected list of destinations, got: {type(data)}")

    required = {"id", "name", "country", "match_pct", "description", "daily_cost", "hotel_cost", "estimated_total"}
    for dest in data:
        if not isinstance(dest, dict) or not required.issubset(dest.keys()):
            raise GeminiError(f"Destination missing required fields: {dest}")

    return data[:6]


def get_ai_itinerary(answers: dict, destinations: list[dict]) -> dict:
    """
    Call Gemini and return itinerary dict with days, cost_breakdown, packing_list.
    Raises GeminiError on any failure.
    """
    model = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
    client = _get_client()

    days_total = answers.get("days", 7)
    travellers = answers.get("travellers", 1)

    city_nights = "\n".join(
        f"  - {d.get('name', d.get('id', '?'))}, {d.get('country', '')}: {d.get('nights', days_total)} nights"
        for d in destinations
    )

    raw_styles = answers.get("travel_style", [])
    if isinstance(raw_styles, str):
        raw_styles = [raw_styles]

    prompt = f"""You are a travel planner. Create a detailed, practical day-by-day itinerary for this trip. Name real places, restaurants, and neighbourhoods — no generic placeholders.

TRIP DETAILS:
- Destination(s): {", ".join(d.get("name", "") for d in destinations)}
- Duration: {days_total} days
- Travellers: {travellers} ({answers.get("group_type", "solo")})
- Budget: €{answers.get("budget", 1500)} per person
- Style: {_fmt(raw_styles, "open")}, {answers.get("pace", "balanced")} pace
- Getting around: {_fmt(answers.get("transport", []))}
- Interests: {_fmt(answers.get("interests", []))}
- Food: {_fmt(answers.get("food", []))}
- Vibe: {_fmt(answers.get("vibe", []))}

NIGHTS PER CITY:
{city_nights}

Return a JSON object with exactly these three keys:

"days": array of {days_total} objects, each with:
  - "day": integer
  - "city": city name for that day
  - "morning": specific morning activity — name a real attraction, market, or neighbourhood
  - "afternoon": specific afternoon activity — name a real place or experience
  - "evening": dinner recommendation — name a specific area or restaurant type, mention a local dish to try
  - "daily_cost": integer, estimated euros per person that day (activities + food, no accommodation)

"cost_breakdown": {{
  "flights": integer (euros, whole group),
  "accommodation": integer (euros, whole group),
  "food": integer (euros, whole group),
  "activities": integer (euros, whole group),
  "total": integer (sum of above)
}}

"packing_list": array of 12–15 specific, practical items for this exact destination and style

Return only the JSON object — no markdown, no explanation."""

    try:
        from google.genai import types
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                max_output_tokens=6000,
                temperature=0.7,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        data = _parse_json(response.text)
    except GeminiError:
        raise
    except Exception as e:
        raise GeminiError(f"Gemini API call failed: {e}") from e

    if not isinstance(data, dict):
        raise GeminiError(f"Expected dict, got: {type(data)}")
    for key in ("days", "cost_breakdown", "packing_list"):
        if key not in data:
            raise GeminiError(f"Missing required key in itinerary response: {key}")

    return data
