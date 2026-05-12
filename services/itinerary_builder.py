"""Generate a day-by-day itinerary for one or multiple destinations.

Tries Gemini first; falls back to the template-based builder if the
API is unavailable or returns an invalid response.
"""

import os

_PACKING_ESSENTIALS = [
    "Passport & travel documents",
    "Travel insurance card",
    "Phone charger & adaptor",
    "Comfortable walking shoes",
    "Lightweight daypack",
    "Reusable water bottle",
    "Sunscreen",
    "Camera or phone mount",
]

_PACKING_BY_STYLE = {
    "beach": ["Swimwear", "Beach towel", "Flip flops", "Snorkelling gear"],
    "nature": ["Hiking boots", "Rain jacket", "Trekking poles", "Thermal layer"],
    "adventure": ["Hiking boots", "Rain jacket", "Quick-dry clothing", "First-aid kit"],
    "city": ["Smart-casual outfit", "City transit card", "Portable umbrella"],
    "culture": ["Modest clothing for religious sites", "Museum memberships app", "Notebook"],
}


def build_itinerary(answers: dict, destinations: list) -> dict:
    """
    answers      — quiz answers dict
    destinations — list of dest dicts, each may have a 'nights' key

    Returns itinerary dict with days, cost_breakdown, packing_list,
    destinations, answers, and source ('ai' or 'static').
    """
    try:
        from services.gemini_client import get_ai_itinerary, GeminiError
        ai_data = get_ai_itinerary(answers, destinations)
        return {
            **ai_data,
            "destinations": destinations,
            "answers": answers,
            "source": "ai",
        }
    except Exception:
        pass

    # Static fallback — template-based builder
    return _build_static_itinerary(answers, destinations)


def _build_static_itinerary(answers: dict, destinations: list) -> dict:
    days_total = answers.get("days", 7)
    travellers = answers.get("travellers", 1)
    style = answers.get("travel_style", [])
    if isinstance(style, list):
        style = style[0] if style else "city"

    day_plans = []
    day_num = 1

    for dest in destinations:
        nights = dest.get("nights", days_total)
        attractions = dest.get("main_attractions", ["Local area"])
        food_tag = (dest.get("food_tags") or ["local cuisine"])[0]

        for night_idx in range(nights):
            if day_num > days_total:
                break
            attr_a = attractions[night_idx % len(attractions)]
            attr_b = attractions[(night_idx + 1) % len(attractions)]
            attr_c = attractions[(night_idx + 2) % len(attractions)]

            day_plans.append({
                "day": day_num,
                "city": dest["name"],
                "morning": f"Explore {attr_a}",
                "afternoon": f"Afternoon at {attr_b}",
                "evening": f"Dinner and evening around {attr_c}",
                "daily_cost": dest.get("daily_cost", 100),
            })
            day_num += 1

    primary = destinations[0]
    total_accommodation = sum(
        d.get("hotel_cost", 100) * d.get("nights", days_total) for d in destinations
    )
    total_food = sum(d.get("daily_cost", 100) * d.get("nights", days_total) * 0.4 for d in destinations)
    total_activities = sum(d.get("daily_cost", 100) * d.get("nights", days_total) * 0.2 for d in destinations)
    flight_cost = 150 + primary.get("daily_cost", 100) * 0.5

    cost_breakdown = {
        "flights": round(flight_cost * travellers),
        "accommodation": round(total_accommodation * travellers),
        "food": round(total_food * travellers),
        "activities": round(total_activities * travellers),
        "total": round((flight_cost + total_accommodation + total_food + total_activities) * travellers),
    }

    packing = list(_PACKING_ESSENTIALS)
    packing.extend(_PACKING_BY_STYLE.get(style.lower(), _PACKING_BY_STYLE["city"]))

    return {
        "days": day_plans,
        "cost_breakdown": cost_breakdown,
        "packing_list": packing,
        "destinations": destinations,
        "answers": answers,
        "source": "static",
    }
