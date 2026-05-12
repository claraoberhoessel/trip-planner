# ADR-004: Gemini AI for Recommendations and Itinerary Generation
Status: ACCEPTED
Date: 2026-05-12 | Initiative: 4 (PLAN-004-gemini-recommendations.md)

## Context

The current recommendation engine scores 30 hardcoded European destinations using a weighted algorithm. The itinerary builder generates day plans by cycling through a destination's `main_attractions` list with template strings ("Explore {attr}", "Afternoon at {attr}"). Both are functional but limited:

- Recommendations are capped at 30 cities and cannot account for nuance (e.g. a budget traveller who loves hiking and specifically wants Eastern Europe)
- Itinerary text is generic and templated — it reads like a placeholder, not a real trip plan
- Adding a new destination requires manually editing `destinations.json` with all required fields

Gemini 1.5 Flash (free tier: 15 RPM, 1,500 RPD) is a capable model with native structured JSON output support, making it suitable for replacing both services without adding cost.

## Decision

### 1. New shared client: `services/gemini_client.py`

A single module wraps the Gemini API. It is initialised lazily from `GEMINI_API_KEY` env var. Two public functions:

- `get_ai_recommendations(answers: dict) -> list[dict]` — returns 6 destination dicts
- `get_ai_itinerary(answers: dict, destinations: list[dict]) -> dict` — returns days, cost_breakdown, packing_list

Both use `response_mime_type="application/json"` for structured output. Both raise `GeminiError` on failure (API error, timeout, malformed JSON, missing key).

### 2. `services/recommender.py` — AI-first with static fallback

`get_recommendations()` tries `gemini_client.get_ai_recommendations()` first. If it raises `GeminiError`, it falls back to the existing static scoring path. The static path (`score_destination`, `popularity_badge`) remains in `utils/scoring.py` unchanged.

Fallback is transparent to the caller — the route and templates see the same response shape regardless of which path ran. A `source` key (`"ai"` or `"static"`) is included in the response for debugging but not shown in the UI.

### 3. `services/itinerary_builder.py` — AI-first with static fallback

`build_itinerary()` tries `gemini_client.get_ai_itinerary()` first. If it raises `GeminiError`, it falls back to the existing template-based path. Same transparent fallback pattern.

### 4. Gemini model

`gemini-1.5-flash` — fast, free, well-established structured output support. Model name configurable via `GEMINI_MODEL` env var so it can be upgraded without a code change.

### 5. JSON schema

Gemini is given an explicit JSON schema in the prompt. The client validates the parsed response has required top-level keys before returning it. If validation fails, `GeminiError` is raised and the fallback runs.

**Recommendations schema** (array of 6):
```json
{
  "id": "string (url-safe slug, e.g. 'zagreb')",
  "name": "string",
  "country": "string",
  "match_pct": "integer 0–100",
  "badge": "Classic | Trending | Hidden Gem",
  "description": "string (2 sentences)",
  "daily_cost": "integer (euros/person/day)",
  "hotel_cost": "integer (euros/night)",
  "estimated_total": "integer (full trip cost for the group)",
  "travel_styles": ["array of strings"],
  "why": "string (1 sentence explaining the match)"
}
```

**Itinerary schema**:
```json
{
  "days": [{"day": 1, "city": "string", "morning": "string", "afternoon": "string", "evening": "string", "daily_cost": 80}],
  "cost_breakdown": {"flights": 0, "accommodation": 0, "food": 0, "activities": 0, "total": 0},
  "packing_list": ["string"]
}
```

### 6. Loading states

Gemini calls take 2–5 seconds. The quiz form at step 10 and the "Build my itinerary" links on the results page get a JS loading overlay (full-screen, branded, with a spinner) that shows on click and is replaced by the new page when it loads.

### 7. `data/destinations.json` — retained as fallback data only

The file is not deleted. The static scoring fallback still needs it. It is no longer the primary source of truth for recommendations.

## Consequences

### Positive
- Unlimited European destinations — Gemini can recommend any city, not just 30
- Genuinely personalised recommendations with a `why` explanation shown on results cards
- Rich itinerary text: specific restaurants, neighbourhoods, local tips — not templates
- No cost (free tier is sufficient for a project-scale app)
- Itinerary quality dramatically improved

### Negative
- 2–5 second latency added to `/results` and `/itinerary/<dest_id>` (loading states mitigate UX impact)
- `GEMINI_API_KEY` must be set in environment — app degrades to static mode if absent
- Free tier limits: 15 req/min, 1,500 req/day — fine for dev/demo, would need a paid plan for public scale
- Gemini responses are non-deterministic — the same quiz answers may return slightly different results each run

### Neutral
- `data/destinations.json` remains but is no longer the primary data source
- `utils/scoring.py` remains unchanged (used by static fallback)
- Route and template interfaces are unchanged — no cascade of changes

## Alternatives Considered

**Replace services entirely, delete static path**: Simpler code, but the app becomes completely unavailable when the API is down or the key is not set. Rejected — fallback is essential.

**Use Claude API instead of Gemini**: Better output quality, but requires a paid API key. Not appropriate for a student project. Rejected.

**Use Gemini only for itinerary, keep static recommendations**: Misses the main goal (unlimited destinations). Rejected.

**Stream the Gemini response**: Would improve perceived latency. Flask's synchronous architecture makes streaming harder to implement correctly. Deferred — can be added later.
