import json
import os
from utils.scoring import score_destination, popularity_badge, assign_persona

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "destinations.json")


def _load_destinations():
    with open(_DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def get_recommendations(answers: dict, top_n: int = 6) -> dict:
    """Score all destinations and return top results with persona."""
    destinations = _load_destinations()

    scored = []
    for dest in destinations:
        match_pct = score_destination(dest, answers)
        scored.append({
            **dest,
            "match_pct": match_pct,
            "badge": popularity_badge(dest["popularity_score"]),
            "estimated_total": _estimate_total(dest, answers),
        })

    scored.sort(key=lambda d: d["match_pct"], reverse=True)

    return {
        "persona": assign_persona(answers),
        "destinations": scored[:top_n],
        "answers": answers,
    }


def _estimate_total(dest: dict, answers: dict) -> int:
    days = answers.get("days", 7)
    travellers = answers.get("travellers", 1)
    accommodation = dest["hotel_cost"] * max(days - 1, 1)
    food_and_activities = dest["daily_cost"] * days * 0.6
    # Rough flight cost scaled by daily cost proxy for destination remoteness
    flight_cost = 150 + (dest["daily_cost"] * 0.5)
    return round((accommodation + food_and_activities + flight_cost) * travellers)
