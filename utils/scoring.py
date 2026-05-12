"""Weighted destination scoring against user quiz answers."""


WEIGHTS = {
    "travel_style": 25,
    "interests": 20,
    "food": 10,
    "budget": 20,
    "duration": 10,
    "season": 10,
    "popularity": 5,
}


def score_destination(dest: dict, answers: dict) -> int:
    """Return 0–100 score for dest given quiz answers."""
    score = 0

    # Travel style match (travel_style is now a list; handle legacy str too)
    raw_styles = answers.get("travel_style", [])
    if isinstance(raw_styles, str):
        raw_styles = [raw_styles]
    user_styles = {s.lower() for s in raw_styles if s}
    dest_styles = set(dest.get("travel_styles", []))
    if user_styles & dest_styles:
        score += WEIGHTS["travel_style"]
    elif any(us in ds for us in user_styles for ds in dest_styles):
        score += WEIGHTS["travel_style"] * 0.5

    # Interests overlap (partial credit per matching tag)
    user_interests = [i.lower() for i in answers.get("interests", [])]
    dest_interests = [i.lower() for i in dest.get("interests", [])]
    if dest_interests:
        overlap = len(set(user_interests) & set(dest_interests))
        ratio = min(overlap / max(len(user_interests), 1), 1.0)
        score += WEIGHTS["interests"] * ratio

    # Food preference overlap
    user_food = [f.lower() for f in answers.get("food", [])]
    dest_food = [f.lower() for f in dest.get("food_tags", [])]
    if dest_food and user_food:
        food_overlap = len(set(user_food) & set(dest_food))
        food_ratio = min(food_overlap / max(len(user_food), 1), 1.0)
        score += WEIGHTS["food"] * food_ratio

    # Budget fit — daily cost vs budget/days
    budget = answers.get("budget", 1500)
    days = answers.get("days", 7)
    daily_budget = budget / max(days, 1)
    daily_cost = dest.get("daily_cost", 100)
    if daily_cost <= daily_budget:
        score += WEIGHTS["budget"]
    elif daily_cost <= daily_budget * 1.3:
        score += WEIGHTS["budget"] * 0.6
    elif daily_cost <= daily_budget * 1.6:
        score += WEIGHTS["budget"] * 0.3

    # Duration fit — can you spend meaningful time here?
    min_nights = dest.get("min_nights", 2)
    if days >= min_nights * 2:
        score += WEIGHTS["duration"]
    elif days >= min_nights:
        score += WEIGHTS["duration"] * 0.7

    # Season fit — match trip month to best months
    month = answers.get("month", 6)
    best_months = dest.get("best_months", [])
    if month in best_months:
        score += WEIGHTS["season"]
    elif _adjacent_month(month, best_months):
        score += WEIGHTS["season"] * 0.5

    # Popularity/novelty score (normalised 0–100 → weight)
    pop = dest.get("popularity_score", 70)
    score += WEIGHTS["popularity"] * (pop / 100)

    return round(min(score, 100))


def _adjacent_month(month: int, best_months: list) -> bool:
    """True if month is within 1 of any best month (wraps around year)."""
    for m in best_months:
        if abs(month - m) <= 1 or abs(month - m) >= 11:
            return True
    return False


def popularity_badge(pop_score: int) -> str:
    if pop_score >= 90:
        return "Classic"
    if pop_score >= 78:
        return "Trending"
    return "Hidden Gem"


def assign_persona(answers: dict) -> str:
    raw_styles = answers.get("travel_style", [])
    if isinstance(raw_styles, str):
        raw_styles = [raw_styles]
    styles = {s.lower() for s in raw_styles if s}

    budget = answers.get("budget", 1500)
    interests = set(answers.get("interests", []))
    vibes = set(answers.get("vibe", []))

    if budget < 800:
        budget_label = "Budget"
    elif budget < 2500:
        budget_label = "Mid-Range"
    else:
        budget_label = "Luxury"

    if "museums" in interests or "culture" in styles:
        interest_label = "Culture-Loving"
    elif "beaches" in interests or "sunsets" in interests or "beach" in styles:
        interest_label = "Sun-Seeking"
    elif "hiking" in interests or "skiing" in interests or "nature" in styles or "adventure" in styles:
        interest_label = "Adventure"
    elif "nightlife" in interests or "party-nightlife" in vibes or "rooftop-bars" in interests:
        interest_label = "Nightlife-Chasing"
    elif "food-tours" in interests or "local-markets" in interests or "foodie-scene" in vibes:
        interest_label = "Foodie"
    elif "spa-wellness" in interests or "total-relaxation" in vibes:
        interest_label = "Wellness"
    else:
        interest_label = "Free-Spirited"

    return f"You're a {interest_label} {budget_label} Explorer"
