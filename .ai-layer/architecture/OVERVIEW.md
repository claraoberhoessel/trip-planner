# Architecture Overview

## System Map

```
Browser
  │
  │  HTTP (form POST / GET)
  ▼
run.py  ← entry point → create_app()
  │
app/__init__.py  ← application factory (registers blueprints, extensions, error handlers)
  │
  ├── app/blueprints/main/routes.py   ← main_bp (quiz, results, itinerary, save, trips)
  │       ├── services/recommender.py      ← scoring + top-N selection
  │       │       └── utils/scoring.py    ← pure scoring functions
  │       ├── services/itinerary_builder.py  ← day-by-day plan + cost + packing
  │       └── services/route_planner.py    ← multi-city route construction
  │               └── data/destinations.json  ← flat JSON dataset (30 cities)
  │
  ├── app/blueprints/auth/routes.py   ← auth_bp (/auth/login, /auth/register, /auth/logout)
  │       └── app/blueprints/auth/service.py  ← register_user(), authenticate_user()
  │
  ├── app/models/user.py        ← User (id, email, password_hash, created_at)
  ├── app/models/saved_trip.py  ← SavedTrip (user_id, destination_id, answers_json, saved_at)
  │
  └── instance/wanderly.db  ← SQLite (auto-created via db.create_all())
```

## Pages and Their Routes

| Route | Auth required | Template | What it does |
|---|---|---|---|
| `GET /` | No | `landing.html` | Hero page — "Get Started" + "Log In" CTAs |
| `GET /quiz?step=N` | No | `quiz.html` | Renders question N (1–10) |
| `POST /quiz/submit` | No | — | Saves answer to session, redirects to next step or `/results` |
| `GET /results` | No | `results.html` | Calls `get_recommendations()`, shows top 6 destinations |
| `GET /itinerary/<dest_id>` | No | `itinerary.html` | Calls `build_itinerary()` (and `build_route()` if city-hopping) |
| `POST /itinerary/<dest_id>/save` | **Yes** | — | Saves trip to `SavedTrip` table, redirects back to itinerary |
| `POST /itinerary/<dest_id>/unsave` | **Yes** | — | Removes saved trip, redirects back to itinerary |
| `GET /trips` | **Yes** | `trips.html` | Lists all saved trips for the logged-in user |
| `GET /api/destinations/search?q=` | No | JSON | Autocomplete for origin city field |
| `GET /auth/login` | No | `auth/login.html` | Login form |
| `POST /auth/login` | No | — | Validates credentials, calls `login_user()`, redirects |
| `GET /auth/register` | No | `auth/register.html` | Registration form |
| `POST /auth/register` | No | — | Creates user, calls `login_user()`, redirects |
| `GET /auth/logout` | Yes | — | Calls `logout_user()`, redirects to landing |

## Data Flow

### Quiz → Itinerary (anonymous)
1. User fills quiz step → `POST /quiz/submit` → answer saved to `session["answers"]`
2. After step 10 → redirect to `/results`
3. `/results` → reads `session["answers"]` → calls `get_recommendations(answers)` → renders top 6
4. User clicks a destination → `GET /itinerary/<dest_id>`
5. `/itinerary/<dest_id>` → reads session + destinations.json → calls `build_itinerary()` → renders plan

### Save Trip (requires login)
6. User clicks "Save this trip" → `POST /itinerary/<dest_id>/save`
7. If not logged in → redirect to `/auth/login?next=/itinerary/<dest_id>` → login → redirect back
8. If logged in → create `SavedTrip(user_id, destination_id, answers_json=session["answers"])` → commit
9. `GET /trips` → load all `SavedTrip` for `current_user` → render list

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

## Directory Structure

```
run.py                          ← entry point
requirements.txt
.gitignore
app/
  __init__.py                   ← create_app() factory
  config.py                     ← Config / DevelopmentConfig / TestingConfig
  extensions.py                 ← db = SQLAlchemy(); login_manager = LoginManager()
  exceptions.py                 ← AppError(status_code, message)
  models/
    user.py                     ← User model
    saved_trip.py               ← SavedTrip model
  blueprints/
    main/
      __init__.py               ← main_bp
      routes.py                 ← all public routes + save/unsave/trips
    auth/
      __init__.py               ← auth_bp (url_prefix="/auth")
      routes.py                 ← login, register, logout
      service.py                ← register_user(), authenticate_user() — no Flask types
services/                       ← unchanged business logic (no Flask types)
  recommender.py
  itinerary_builder.py
  route_planner.py
utils/                          ← unchanged pure functions
  scoring.py
templates/
  landing.html
  quiz.html
  results.html
  itinerary.html
  trips.html
  error.html
  404.html
  500.html
  auth/
    login.html
    register.html
data/
  destinations.json
instance/
  wanderly.db                   ← auto-created, git-ignored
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

### `app/blueprints/auth/service.py`
Auth business logic. No Flask HTTP types.
- `register_user(email, password)` → `User` or raises `AppError(409)`
- `authenticate_user(email, password)` → `User` or raises `AppError(401)`
