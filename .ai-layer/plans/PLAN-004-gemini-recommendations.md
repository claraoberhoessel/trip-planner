# Plan: Gemini AI Recommendations and Itinerary
Initiative: 4 | Slug: gemini-recommendations | Status: APPROVED
Date: 2026-05-12 | ADR: ADR-004-gemini-recommendations.md

## Context

Replace static JSON-based scoring and template-based itinerary with Gemini 1.5 Flash API calls. Both services keep a static fallback so the app remains functional when the API is unavailable.

## Scope

**In scope:**
- `services/gemini_client.py` — new shared Gemini wrapper
- `services/recommender.py` — AI-first, static fallback
- `services/itinerary_builder.py` — AI-first, static fallback
- `app/config.py` — add `GEMINI_API_KEY` and `GEMINI_MODEL`
- `requirements.txt` — add `google-generativeai`
- Loading overlay on quiz step 10 (before results) and results page (before itinerary)
- `templates/results.html` — add `why` field to destination cards
- `state/deployment.md`, `OVERVIEW.md`, `CAP-001` — state file updates

**Out of scope:**
- Streaming responses
- Caching Gemini responses (future debt)
- Changing the quiz questions or answer format

## Implementation Steps

### Phase 1 — Gemini Client

- [ ] **Step 1**: Add dependency
  - Add `google-generativeai>=0.8.0` to `requirements.txt`
  - Run `pip install google-generativeai` in the active environment

- [ ] **Step 2**: Config
  - Add to `app/config.py`:
    ```python
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
    ```
  - Note: `services/gemini_client.py` reads directly from `os.environ` (not Flask config) to stay Flask-free per Invariant #6

- [ ] **Step 3**: `services/gemini_client.py`
  - Define `class GeminiError(Exception)` — raised on any API or parsing failure
  - No Flask imports — read `GEMINI_API_KEY` and `GEMINI_MODEL` directly from `os.environ` at function call time (not module level, to avoid errors when key is absent at import). This keeps the service Flask-free per Invariant #6.
  - Add `_month_name(month: int) -> str` helper that converts int 1–12 to "January"…"December"
  - `get_ai_recommendations(answers: dict) -> list[dict]`:
    - Build prompt from answers (see Prompt section below)
    - Call Gemini with `response_mime_type="application/json"`
    - Parse response text as JSON
    - Validate: must be a list of 6 dicts each containing `id`, `name`, `country`, `match_pct`, `description`, `daily_cost`, `hotel_cost`, `estimated_total`
    - Raise `GeminiError` on API exception, JSON parse error, or validation failure
  - `get_ai_itinerary(answers: dict, destinations: list[dict]) -> dict`:
    - Build prompt from answers + destinations
    - Call Gemini with `response_mime_type="application/json"`
    - Validate: must have `days` (list), `cost_breakdown` (dict with flights/accommodation/food/activities/total), `packing_list` (list)
    - Raise `GeminiError` on failure

### Phase 2 — Update Services

- [ ] **Step 4**: `services/recommender.py`
  - Replace body of `get_recommendations()`:
    ```python
    try:
        from services.gemini_client import get_ai_recommendations, GeminiError
        ai_dests = get_ai_recommendations(answers)
        return {"persona": assign_persona(answers), "destinations": ai_dests, "answers": answers, "source": "ai"}
    except (GeminiError, Exception):
        # fallback to static scoring
        ...existing static code...
        return {..., "source": "static"}
    ```
  - Keep all existing static scoring code below the try/except as the fallback
  - `assign_persona()` is always called regardless of path (it's fast and deterministic)

- [ ] **Step 4b**: Store AI destinations in session (`app/blueprints/main/routes.py`)
  - After `data = get_recommendations(answers)` in the `results()` route:
    ```python
    if data.get("source") == "ai":
        session["ai_destinations"] = {d["id"]: d for d in data["destinations"]}
    ```
  - This stores AI-generated destination dicts keyed by slug so the itinerary route can look them up
  - Update the `itinerary()` route: after `dest_map = {d["id"]: d for d in all_dests}`, add:
    ```python
    ai_dest_map = session.get("ai_destinations", {})
    dest_map = {**dest_map, **ai_dest_map}  # AI destinations override/supplement JSON
    ```
  - Now any AI-recommended city is resolvable regardless of whether it's in destinations.json

- [ ] **Step 5**: `services/itinerary_builder.py`
  - Replace body of `build_itinerary()`:
    ```python
    try:
        from services.gemini_client import get_ai_itinerary, GeminiError
        ai_data = get_ai_itinerary(answers, destinations)
        return {**ai_data, "destinations": destinations, "answers": answers, "source": "ai"}
    except (GeminiError, Exception):
        # fallback to existing template builder
        ...existing code...
        return {..., "source": "static"}
    ```
  - Keep all existing template-based code as fallback

### Phase 3 — Loading States

- [ ] **Step 6**: Quiz loading overlay (step 10)
  - In `templates/quiz.html`, add a hidden full-screen overlay div (purple gradient, Wanderly logo, spinner, "Finding your perfect destinations…")
  - On `quiz-form` submit when `step == 10`: show the overlay
  - Overlay must not block form submission — show it after the form starts submitting

- [ ] **Step 7**: Itinerary loading overlay (results page)
  - In `templates/results.html`, wrap each "Build my itinerary →" link to trigger the same overlay on click
  - Overlay text: "Building your itinerary…"

### Phase 4 — Template Updates

- [ ] **Step 8**: Add `why` field to results cards
  - In `templates/results.html`, show `dest.why` as a small italic line inside each destination card (below description, above tags)
  - Only render if `dest.why` exists (static fallback won't have it): `{% if dest.why %}`

- [ ] **Step 9**: State file updates
  - Update `state/deployment.md` — add `GEMINI_API_KEY` and `GEMINI_MODEL` env vars, add `google-generativeai` to deps, note free tier limits
  - Update `architecture/OVERVIEW.md` — add `services/gemini_client.py` to system map
  - Update `capability/CAP-001` — note that `/results` and `/itinerary/<dest_id>` now call external API with fallback; add latency note

## Prompts

### Recommendations prompt
```
You are a travel expert. Given these quiz answers, recommend exactly 6 European destinations
that best match the traveller's preferences. Be creative — go beyond the obvious capitals.

Quiz answers:
- Origin: {origin}
- Trip duration: {days} days in {month_name}
- Budget: €{budget} per person (group of {travellers}, {group_type})
- Travel style: {travel_style}
- Pace: {pace}
- Food preferences: {food or "no preference"}
- Interests: {interests or "general"}
- Trip mode: {trip_mode}

Return a JSON array of exactly 6 objects. Each object must have:
- id: url-safe slug (lowercase, hyphens, e.g. "san-sebastian")
- name: city/region name
- country: country name
- match_pct: integer 0-100 reflecting how well this matches the preferences
- badge: one of "Classic", "Trending", or "Hidden Gem"
- description: exactly 2 sentences describing the destination
- daily_cost: estimated euros per person per day (food + activities, exclude accommodation)
- hotel_cost: estimated euros per person per night for mid-range accommodation
- estimated_total: estimated total trip cost in euros for the whole group
- travel_styles: array of applicable styles from [beach, city, nature, culture, adventure]
- why: one sentence explaining specifically why this matches these quiz answers

Sort by match_pct descending. Return only the JSON array, no other text.
```

### Itinerary prompt
```
You are a travel planner. Create a detailed day-by-day itinerary for this trip.

Trip details:
- Destination(s): {destination_names}
- Duration: {days} days
- Travellers: {travellers} ({group_type})
- Travel style: {travel_style}, {pace} pace
- Budget: €{budget} per person
- Interests: {interests}
- Food preferences: {food}
- Trip mode: {trip_mode}

Day allocation by city: {city_nights}

Return a JSON object with exactly these keys:
- days: array of {days} objects, each with: day (int), city (string), morning (string — specific activity with named places), afternoon (string), evening (string — dinner recommendation with cuisine type), daily_cost (int, euros per person)
- cost_breakdown: object with flights, accommodation, food, activities, total (all integers, euros, for the whole group)
- packing_list: array of 10-14 specific packing items for this trip style and destination

Be specific — name actual neighbourhoods, restaurants, and attractions. Do not use placeholder text.
Return only the JSON object, no other text.
```

## Open Questions

1. **Gemini API key absent**: If `GEMINI_API_KEY` is not set, the try/except catches the initialisation error and falls back to static. Acceptable — app works without a key but gives static results.
2. **Caching**: Same quiz answers → same API call repeated. Out of scope — noted as future debt.
3. **Token limits**: Cap at `max_output_tokens=2048`. If truncation causes invalid JSON, `GeminiError` → fallback.
4. **City hopping with AI destinations**: `route_planner.py` uses `dest.get("logical_next", [])` to build multi-city routes. AI-generated destinations won't have a `logical_next` field, so the route builder will stop after the first city. For `trip_mode == "hopping"`, include the multi-city route request directly in the itinerary prompt instead of relying on `route_planner.py`. The itinerary prompt already handles this via `{city_nights}`. The route must skip `build_route()` entirely when AI destinations are in use — check `session.get("ai_destinations")` in the itinerary route and build a single-city route dict for AI dests (the AI itinerary prompt handles multi-city itself).

## Risks

- **Malformed JSON**: Gemini occasionally returns JSON with trailing commas or comments. The `json.loads()` call will fail → `GeminiError` → fallback. Acceptable.
- **Schema drift**: If Gemini omits a required field, validation raises `GeminiError` → fallback. Acceptable.
- **Rate limit (15 RPM)**: If multiple users hit `/results` simultaneously, requests may be throttled. Free tier is not suitable for public deployment — noted in deployment.md.
- **Non-determinism**: The same quiz answers may return different destinations each run. This is a feature (variety), but worth noting.
