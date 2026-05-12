# Tech Debt

Aggregated from review of initial build (2026-05-12).

## Active Items

### TD-001: food_tags format mismatch breaks food scoring
**Severity: High** | Source: `data-model.md` data issue  
Quiz step 7 submits food values as hyphenated slugs (`"street-food"`, `"fine-dining"`, `"local-cuisine"`) via `tag.lower().replace(' ','-')`. Destinations.json uses space-separated strings (`"street food"`, `"fine dining"`, `"local cuisine"`). The set intersection in `utils/scoring.py` will never match on multi-word tags, so the food weight (10 points) is effectively dead for those values. `"seafood"` and `"vegetarian"` do match since they're single words.  
**Fix:** Normalise one side to match the other — easiest to normalise destinations.json food_tags to hyphenated slugs, or normalise quiz values on the server side in `quiz_submit()`.

### TD-002: No automated tests
**Severity: Medium**  
No test suite exists. The scoring algorithm, route planner, and itinerary builder are all untested. A change to weights or scoring logic could silently break recommendations.  
**Fix:** Add pytest tests for `utils/scoring.py` (score_destination edge cases) and `services/route_planner.py` (route building, nights distribution).

### TD-003: Quiz answers lost on Back navigation
**Severity: Medium** | Source: `ux_principles.md` Principle #3  
Navigating Back on the quiz renders a fresh step with default values — the user's previous answer is not pre-populated. The server stores the answer in session, but the template doesn't read it back.  
**Fix:** Pass `answers` from session into the quiz template and pre-populate inputs (slider values, selected cards) on render.

### TD-004: accommodation and group_type collected but unused in scoring
**Severity: Low**  
Quiz collects `accommodation` (hostel/hotel/airbnb/luxury) and `group_type` (solo/couple/family/friends) but neither is used in `score_destination()` or `build_itinerary()`. The `WEIGHTS` dict has no weight for them.  
**Fix:** Either add scoring logic for these fields, or remove them from the quiz if they add no value.

### TD-005: origin city collected but not used for routing or flight cost
**Severity: Low**  
The origin city (step 1) is saved to session and displayed in the UI but is not used for actual flight cost estimation or to exclude destinations near the origin. Flight cost is a rough formula based on `daily_cost` only.  
**Fix:** Either implement distance-based flight cost estimation (using lat/lng + a cost-per-km model), or be transparent in the UI that the flight cost is an approximation independent of origin.

### ~~TD-007~~: Resolved in Initiative 2 — 404/500 error handlers added.
### ~~TD-006~~: Resolved in Initiative 2 — SECRET_KEY now loaded from env via Config class.

### TD-006: Hardcoded SECRET_KEY fallback
**Severity: Low**  
`app.py:9` falls back to `"trip-planner-dev-key-2024"` if `SECRET_KEY` env var is not set. This is fine for local dev but would be a security issue in any deployed environment.  
**Fix:** Add a startup assertion that raises if `SECRET_KEY` is the default in a production environment, or document clearly in `deployment.md` that this must be set before deployment.

### TD-008: Flask-Migrate not in place
**Severity: Low** | Source: REV-002  
`db.create_all()` is used for schema init. Any future schema change (e.g. adding a column to `User` or `SavedTrip`) requires either dropping the database or a manual migration — there is no migration runner.  
**Fix:** Add `Flask-Migrate` when the next schema change is needed. Do not add it speculatively.

### TD-009: Login redirect goes to landing, not /results
**Severity: Low** | Source: REV-002  
PLAN-002 Step 9 specified that a successful login with no `?next` should redirect to `/results`. The implementation redirects to the landing page (`/`). Accepted deviation — redirecting to `/results` is only useful when quiz answers are in session, which is not guaranteed at login time. Recorded here so the discrepancy is visible.

### TD-007: No 404 / 500 error pages
**Severity: Low**  
Flask default error pages are shown for unknown routes and server errors.  
**Fix:** Add `@app.errorhandler(404)` and `@app.errorhandler(500)` handlers with on-brand templates.
