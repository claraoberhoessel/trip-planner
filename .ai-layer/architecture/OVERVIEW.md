# Architecture Overview

## System Map

```
Browser
  │
  │  HTTP (form POST / GET)
  ▼
app.py  ← Flask routes (Controller layer)
  │
  ├── services/recommender.py      ← scoring + top-N selection
  │       └── utils/scoring.py    ← pure scoring functions
  │
  ├── services/itinerary_builder.py  ← day-by-day plan + cost + packing
  │
  └── services/route_planner.py    ← multi-city route construction
          └── data/destinations.json  ← flat JSON dataset (30 cities)
```

## Pages and Their Routes

| Route | Template | What it does |
|---|---|---|
| `GET /` | `landing.html` | Hero page, links to quiz |
| `GET /quiz?step=N` | `quiz.html` | Renders question N (1–10) |
| `POST /quiz/submit` | — | Saves answer to session, redirects to next step or `/results` |
| `GET /results` | `results.html` | Calls `get_recommendations()`, shows top 6 destinations |
| `GET /itinerary/<dest_id>` | `itinerary.html` | Calls `build_itinerary()` (and `build_route()` if city-hopping) |
| `GET /api/destinations/search?q=` | JSON | Autocomplete for origin city field |

## Data Flow

1. User fills quiz step → POST `/quiz/submit` → answer saved to `session["answers"]`
2. After step 10 → redirect to `/results`
3. `/results` → reads `session["answers"]` → calls `get_recommendations(answers)` → renders top 6
4. User clicks a destination → `/itinerary/<dest_id>`
5. `/itinerary/<dest_id>` → reads session + destination data → calls `build_itinerary()` → renders plan

## Session Schema

```python
session["answers"] = {
    "origin":        str,           # free text, step 1
    "days":          int,           # 1–30, step 2
    "month":         int,           # 1–12, derived from today's date at step 2
    "budget":        int,           # euros, 200–5000, step 3
    "travellers":    int,           # 1–20, step 4
    "group_type":    str,           # solo|couple|family|friends, step 4
    "travel_style":  str,           # beach|city|nature|culture|adventure, step 5
    "pace":          str,           # relaxed|balanced|packed, step 6
    "food":          list[str],     # subset of: seafood|street-food|fine-dining|vegetarian|local-cuisine, step 7
    "accommodation": str,           # hostel|hotel|airbnb|luxury, step 8
    "interests":     list[str],     # subset of 12 activity tags, step 9
    "trip_mode":     str,           # single|hopping, step 10
}
```

## Components

### `utils/scoring.py`
Pure functions. No I/O. Takes destination dict + answers dict, returns int 0–100.
- `score_destination(dest, answers)` → int
- `popularity_badge(pop_score)` → "Classic" | "Trending" | "Hidden Gem"
- `assign_persona(answers)` → str (e.g. "You're a Foodie Mid-Range Explorer")

### `services/recommender.py`
Loads destinations.json, scores all 30, sorts by score, returns top N with persona.
- `get_recommendations(answers, top_n=6)` → `{"persona": str, "destinations": list, "answers": dict}`

### `services/itinerary_builder.py`
Generates day-by-day plan from a list of destination dicts (each with a `nights` key).
- `build_itinerary(answers, destinations)` → `{"days": list, "cost_breakdown": dict, "packing_list": list, "destinations": list, "answers": dict}`

### `services/route_planner.py`
Builds a multi-city route using `logical_next` adjacency in destinations.json.
- `build_route(start_dest, all_destinations, answers)` → list of dest dicts with `nights` key
- `PACE_CITIES`: relaxed=(2,3), balanced=(3,4), packed=(4,5)
