"""Generate a day-by-day itinerary for one or multiple destinations."""

import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "destinations.json")

# Generic activity templates by time of day
_MORNING = ["Explore {attraction}", "Morning visit to {attraction}", "Early walk around {attraction}"]
_AFTERNOON = ["Head to {attraction}", "Afternoon at {attraction}", "Discover {attraction}"]
_EVENING = ["Dinner at a local {food} restaurant", "Evening stroll and {food} tasting", "Sunset views near {attraction}"]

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
    answers  — quiz answers dict
    destinations — list of dest dicts (each may have a 'nights' key for multi-city)
    Returns itinerary dict with days, cost_breakdown, packing_list.
    """
    days = answers.get("days", 7)
    travellers = answers.get("travellers", 1)
    budget = answers.get("budget", 1500)
    style = answers.get("travel_style", "city")

    day_plans = []
    day_num = 1

    for dest in destinations:
        nights = dest.get("nights", days)
        attractions = dest.get("main_attractions", ["Local area"])
        food_tag = (dest.get("food_tags") or ["local cuisine"])[0]

        for night_idx in range(nights):
            if day_num > days:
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

    # Cost breakdown
    primary = destinations[0]
    total_accommodation = sum(
        d.get("hotel_cost", 100) * d.get("nights", days) for d in destinations
    )
    total_food = sum(d.get("daily_cost", 100) * d.get("nights", days) * 0.4 for d in destinations)
    total_activities = sum(d.get("daily_cost", 100) * d.get("nights", days) * 0.2 for d in destinations)
    flight_cost = 150 + primary.get("daily_cost", 100) * 0.5

    cost_breakdown = {
        "flights": round(flight_cost * travellers),
        "accommodation": round(total_accommodation * travellers),
        "food": round(total_food * travellers),
        "activities": round(total_activities * travellers),
        "total": round((flight_cost + total_accommodation + total_food + total_activities) * travellers),
    }

    # Packing list
    packing = list(_PACKING_ESSENTIALS)
    packing.extend(_PACKING_BY_STYLE.get(style.lower(), _PACKING_BY_STYLE["city"]))

    return {
        "days": day_plans,
        "cost_breakdown": cost_breakdown,
        "packing_list": packing,
        "destinations": destinations,
        "answers": answers,
    }
