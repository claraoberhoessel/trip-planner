# Capability: Quiz, Recommendations, and Itinerary
Status: STABLE
Date: 2026-05-12 | ADR: none

## What It Does
The end-to-end flow: collect travel preferences via a multi-step quiz, score all destinations, surface the top matches, and generate a personalised itinerary.

## Endpoints

### `GET /`
Renders the landing page. No inputs.

### `GET /quiz?step=N`
Renders question N (1–10).
- `step` defaults to 1 if absent or out of range.

### `POST /quiz/submit`
Saves one step's answer to `session["answers"]` and redirects.
- Body: `step` (int) + step-specific fields (see Session Schema in OVERVIEW.md)
- Redirects to `GET /quiz?step=N+1` or `GET /results` after step 10.

### `GET /results`
Renders top 6 destination matches.
- Reads `session["answers"]`. Redirects to `GET /quiz?step=1` if session is empty.
- Template receives: `persona` (str), `destinations` (list, sorted by match_pct desc), `answers` (dict)

### `GET /itinerary/<dest_id>`
Renders the day-by-day itinerary for a destination.
- `dest_id` must exist in destinations.json; redirects to `/results` otherwise.
- Reads `session["answers"]`. Redirects to quiz if session empty.
- Builds single-city or multi-city route depending on `answers["trip_mode"]`.
- Template receives: `days` (list), `cost_breakdown` (dict), `packing_list` (list), `destinations` (list), `answers` (dict)

### `GET /api/destinations/search?q=`
Autocomplete JSON endpoint.
- `q`: search string, minimum 2 chars (enforced client-side only)
- Returns up to 8 matches: `[{"id": str, "name": str, "country": str}, ...]`
- Matches on `name.lower()` or `country.lower()` containing `q`.

## Auth Requirements
None. The app is fully public with no authentication.

## Constraints & Edge Cases
- If `session["answers"]` is empty, `/results` and `/itinerary/<dest_id>` redirect to the quiz start rather than erroring.
- `trip_mode == "hopping"` triggers `build_route()`. Any other value (including missing) treats as `"single"`.
- `build_route()` stops early if a destination has no unvisited `logical_next` neighbours.
- `build_itinerary()` truncates days if `day_num > days` — handles mismatched nights totals gracefully.

## Dependencies
- `data/destinations.json` — must be present and valid JSON
- `flask.session` — requires `SECRET_KEY` env var (falls back to hardcoded dev key)
