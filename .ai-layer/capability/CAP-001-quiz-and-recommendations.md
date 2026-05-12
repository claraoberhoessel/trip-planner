# Capability: Quiz, Recommendations, Itinerary, and Saved Trips
Status: STABLE
Date: 2026-05-12 | ADR: ADR-002-app-factory-and-auth.md

## What It Does
The end-to-end flow: collect travel preferences via a multi-step quiz, score all destinations, surface the top matches, generate a personalised itinerary, and allow logged-in users to save trips.

## Endpoints

### `GET /`
Renders the landing page. No inputs. Nav shows "Log In" / "Sign Up" (anonymous) or "My Trips" / "Log out" (authenticated).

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
- Template receives: `days` (list), `cost_breakdown` (dict), `packing_list` (list), `destinations` (list), `answers` (dict), `dest_id` (str), `is_saved` (bool)

### `POST /itinerary/<dest_id>/save` — **requires login**
Saves the current itinerary to the logged-in user's account.
- Reads `session["answers"]` and destination from destinations.json.
- Creates `SavedTrip` record; no-ops if already saved (no duplicates).
- Redirects back to `GET /itinerary/<dest_id>` with a flash message.

### `POST /itinerary/<dest_id>/unsave` — **requires login**
Removes a saved trip.
- Deletes `SavedTrip` for `(current_user.id, dest_id)` if it exists.
- Redirects back to `GET /itinerary/<dest_id>` with a flash message.

### `GET /trips` — **requires login**
Lists all saved trips for the logged-in user, ordered by `saved_at` descending.
- Template receives: `saved_trips` (list of `SavedTrip`), `has_session` (bool — whether quiz answers are in session)
- Shows a session-expiry warning banner if `has_session` is false and saved trips exist.

### `GET /api/destinations/search?q=`
Autocomplete JSON endpoint.
- `q`: search string, minimum 2 chars (enforced client-side only)
- Returns up to 8 matches: `[{"id": str, "name": str, "country": str}, ...]`
- Matches on `name.lower()` or `country.lower()` containing `q`.

### `GET /auth/login` + `POST /auth/login`
Login form. On successful POST: validates credentials via `authenticate_user()`, calls `login_user()`, redirects to `?next` (if safe) or landing page.

### `GET /auth/register` + `POST /auth/register`
Registration form. On successful POST: calls `register_user()`, calls `login_user()`, redirects to landing.

### `GET /auth/logout` — **requires login**
Calls `logout_user()`, redirects to landing.

## Auth Requirements

| Endpoint | Auth required |
|---|---|
| All quiz, results, itinerary, search routes | No — fully public |
| `POST /itinerary/<dest_id>/save` | Yes — `@login_required` |
| `POST /itinerary/<dest_id>/unsave` | Yes — `@login_required` |
| `GET /trips` | Yes — `@login_required` |
| `GET /auth/logout` | Yes — `@login_required` |

Unauthenticated users hitting a `@login_required` route are redirected to `/auth/login?next=<original_url>` by Flask-Login.

## Constraints & Edge Cases
- If `session["answers"]` is empty, `/results` and `/itinerary/<dest_id>` redirect to the quiz start rather than erroring.
- `trip_mode == "hopping"` triggers `build_route()`. Any other value (including missing) treats as `"single"`.
- `build_route()` stops early if a destination has no unvisited `logical_next` neighbours.
- `build_itinerary()` truncates days if `day_num > days` — handles mismatched nights totals gracefully.
- Save is idempotent: saving an already-saved trip returns silently without creating a duplicate.
- The `?next` redirect on login is validated with `urlparse` to prevent open-redirect via protocol-relative URLs.

## Dependencies
- `data/destinations.json` — must be present and valid JSON
- `instance/wanderly.db` — SQLite DB, auto-created on first run
- `SECRET_KEY` env var — required for session signing (has dev fallback; must be set for production)
