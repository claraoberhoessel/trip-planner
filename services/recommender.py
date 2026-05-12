import json
import os
from utils.scoring import score_destination, popularity_badge, assign_persona

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "destinations.json")


def _load_destinations():
    with open(_DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def get_recommendations(answers: dict, top_n: int = 6) -> dict:
    """Return top destination recommendations with persona.

    Tries Gemini first; falls back to static scoring if the API is
    unavailable or returns an invalid response.
    """
    persona = assign_persona(answers)

    try:
        from services.gemini_client import get_ai_recommendations, GeminiError
        destinations = get_ai_recommendations(answers)
        return {
            "persona": persona,
            "destinations": destinations,
            "answers": answers,
            "source": "ai",
        }
    except Exception:
        pass

    # Static fallback
    all_dests = _load_destinations()
    scored = []
    for dest in all_dests:
        match_pct = score_destination(dest, answers)
        scored.append({
            **dest,
            "match_pct": match_pct,
            "badge": popularity_badge(dest["popularity_score"]),
            "estimated_total": _estimate_total(dest, answers),
        })
    scored.sort(key=lambda d: d["match_pct"], reverse=True)

    return {
        "persona": persona,
        "destinations": scored[:top_n],
        "answers": answers,
        "source": "static",
    }


def _estimate_total(dest: dict, answers: dict) -> int:
    days = answers.get("days", 7)
    travellers = answers.get("travellers", 1)
    accommodation = dest["hotel_cost"] * max(days - 1, 1)
    food_and_activities = dest["daily_cost"] * days * 0.6
    flight_cost = 150 + (dest["daily_cost"] * 0.5)
    return round((accommodation + food_and_activities + flight_cost) * travellers)
