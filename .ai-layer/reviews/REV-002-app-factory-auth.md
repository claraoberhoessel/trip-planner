# Review: Application Factory, Blueprints, and Auth
Initiative: 2 | Slug: app-factory-auth | Plan: PLAN-002-app-factory-auth.md | Date: 2026-05-12
Reviewer: Claude (Reviewer sub-agent)
Post-review fixes applied: 2026-05-12 (all open items resolved)

## What Was Built

The app was refactored from a monolithic `app.py` to an application factory (`app/__init__.py`) with two blueprints (`main_bp`, `auth_bp`), a `Config` hierarchy, custom error handling via `AppError`, and a SQLite-backed `User`/`SavedTrip` model via Flask-SQLAlchemy. Register, login, and logout routes were added with a clean service layer (`auth/service.py`) containing no Flask HTTP types. Save, unsave, and My Trips endpoints were added with `@login_required`, and all templates were updated with auth-aware nav and three-state save UI on the itinerary page.

---

## Plan Compliance

| Step | Status | Notes |
|---|---|---|
| Step 1 — Package structure + extensions + run.py | COMPLETE | All directories and files created. `run.py` matches ADR spec exactly. |
| Step 2 — Config class | PARTIAL | `Config.SQLALCHEMY_DATABASE_URI` defaults to `"sqlite:///wanderly.db"` (resolves to `instance/wanderly.db` only when Flask is running from the project root). The env var key is `DATABASE_URL`, not `SQLALCHEMY_DATABASE_URI` — that is fine, but undocumented. `.gitignore` created and covers `instance/` and `*.db`. |
| Step 3 — Error handling | PARTIAL | `AppError`, `@app.errorhandler(404)`, and `@app.errorhandler(500)` are registered. `templates/404.html` and `templates/500.html` exist. However `__init__.py:43` renders `"error.html"` for `AppError` exceptions and **`templates/error.html` does not exist** — any raised `AppError` will produce a 500 `TemplateNotFound` error instead of the intended response. |
| Step 4 — Main blueprint | COMPLETE | `main_bp` created, all existing routes moved, `app.py` deleted. |
| Step 5 — Add dependencies | COMPLETE | `requirements.txt` contains `Flask-SQLAlchemy==3.1.1` and `Flask-Login==0.6.3`. |
| Step 6 — User and SavedTrip models | COMPLETE | Both models match the ADR schema. `set_password`/`check_password` use werkzeug. `SavedTrip.answers` property deserialises on read. Uses `datetime.now(timezone.utc)` rather than the deprecated `datetime.utcnow` — a positive deviation. |
| Step 7 — Wire extensions | COMPLETE | `db.init_app`, `login_manager.init_app`, `login_view`, `login_message`, `user_loader`, and `db.create_all()` inside an app context are all present. |
| Step 8 — Auth service | COMPLETE | No Flask HTTP types. No `flask.request`, `flask.session`, `flask.Response`, or `flask.redirect`. Takes and returns plain Python types. |
| Step 9 — Auth blueprint + routes | PARTIAL | Login and register routes deviate from the plan: on successful login with no `?next`, the plan specifies redirect to `/results`; code redirects to `url_for("main.landing")` (`/`) at `routes.py:27`. On register success, plan specifies redirect to `/`; code redirects to `url_for("main.landing")` — that part matches. The `?next` validation uses `startswith("/")` which is **insufficient** (see Security section). |
| Step 10 — Auth templates | COMPLETE | `templates/auth/login.html` and `templates/auth/register.html` created. Server-side error rendering works without JavaScript. Tailwind CDN only. Visual style consistent with other templates. |
| Step 11 — Save trip endpoints | COMPLETE | `POST /itinerary/<dest_id>/save`, `POST /itinerary/<dest_id>/unsave`, and `GET /trips` implemented with `@login_required`. Duplicate save prevented. Flash messages present. The plan specifies "show a 'retake quiz' prompt if session is empty" on the `GET /trips` page — **this prompt is not implemented** (see Open Items #7). |
| Step 12 — Template updates | COMPLETE | `itinerary.html` has all three save states. `landing.html` nav updated. `results.html` and `quiz.html` nav updated. Flash message blocks present on `itinerary.html`, `results.html`, and `trips.html`. |
| Step 13 — State file updates | PARTIAL | `deployment.md` updated with new deps and env vars. `tech-debt.md` marks TD-006 and TD-007 resolved. `system-state.md` updated. `data-model.md` has User schema. **`OVERVIEW.md` was not updated** — still references `app.py` as the controller layer and lists no auth routes or auth blueprint. **`CAP-001` was not updated** — still states "None. The app is fully public with no authentication" and lists no save/unsave/trips endpoints. **`invariants.md` was not updated** — Invariants #1 ("No database") and #2 ("No user accounts") were not replaced as required by both the plan and ADR-002. |

---

## Invariant & Security Check

1. **Invariant #1 / #2 — STALE** (`intent/invariants.md:7-8`): Invariants #1 ("No database") and #2 ("No user accounts") still read as active constraints. ADR-002 and PLAN-002 Step 13 both require these to be replaced. The code correctly implements the new behaviour, but the authoritative constraint document contradicts it. Any future session reading `invariants.md` will be given incorrect constraints.

2. **Invariant #4 — PASS**: The two-layer architecture invariant has been correctly superseded by the blueprint+service structure introduced in this initiative and documented in ADR-002. The service layer (`auth/service.py`) is clean.

3. **Invariant #6 — PASS** (`app/blueprints/auth/service.py:1-22`): Auth service imports only `db`, `User`, and `AppError`. No `flask.request`, `flask.session`, `flask.Response`, or `flask.redirect`. Fully compliant.

4. **Open redirect vulnerability — FAIL** (`app/blueprints/auth/routes.py:25`): The `next` parameter is validated with `next_page.startswith("/")`. This check does not block protocol-relative URLs: `//evil.com` starts with `/` and a browser will treat it as `https://evil.com` after redirect. An attacker can craft `/auth/login?next=//attacker.com` and redirect a victim after authentication. The fix is `urllib.parse.urlparse(next_page).netloc == ""` (or Flask's `is_safe_url` pattern) rather than `startswith("/")`. The same `?next` value is reflected unescaped into the login form's `action` attribute at `templates/auth/login.html:48` — Jinja2's auto-escaping prevents XSS here, but the redirect vulnerability in the route handler is real.

5. **Password storage — PASS** (`app/models/user.py:18`): Passwords are hashed via `werkzeug.security.generate_password_hash` before persistence. Plain-text password is never stored.

6. **SQL injection — PASS**: All queries use SQLAlchemy ORM (`filter_by`, `db.session.get`). No raw SQL strings.

7. **Session fixation — PASS**: `login_user()` is called after credential validation (`routes.py:23`). Flask-Login regenerates the session cookie on `login_user()` by default.

8. **Blueprint circular import — PASS** (`app/__init__.py:35-36`): Both blueprint imports are deferred inside `create_app()`. The blueprint `__init__` files register routes at definition time via `from . import routes`, but this only executes when the blueprint package is imported, which only happens inside `create_app()`. No module-level imports of blueprints outside the factory.

9. **`db.create_all()` placement — PASS** (`app/__init__.py:30-32`): Called inside `with app.app_context()`. SQLAlchemy `create_all()` is idempotent for existing tables.

10. **`WTF_CSRF_ENABLED = False` in TestingConfig — INFORMATIONAL** (`app/config.py:17`): Flask-WTF is not in `requirements.txt`. This config key is silently ignored if Flask-WTF is absent, so it causes no runtime error. It is dead configuration that implies an expected dependency that doesn't exist.

---

## Open Items

1. **`templates/error.html` missing** (`app/__init__.py:43`): The `AppError` handler calls `render_template("error.html", ...)` but that file does not exist in `templates/`. Any route that raises `AppError` (e.g., a 409 on duplicate email if the service were called directly) will result in a `TemplateNotFound` 500 rather than the intended error page. Either create `templates/error.html` or change the handler to use `templates/500.html` with appropriate context.

2. **Open redirect via `//evil.com`** (`app/blueprints/auth/routes.py:25`): Replace `next_page.startswith("/")` with a check that also excludes protocol-relative URLs. Minimal fix:
   ```python
   from urllib.parse import urlparse
   parsed = urlparse(next_page)
   if next_page and not parsed.scheme and not parsed.netloc:
       return redirect(next_page)
   ```

3. **`OVERVIEW.md` not updated** (`.ai-layer/architecture/OVERVIEW.md`): The system map still shows `app.py` as the controller layer. The routes table is missing `/auth/login`, `/auth/register`, `/auth/logout`, `/itinerary/<dest_id>/save`, `/itinerary/<dest_id>/unsave`, and `/trips`. The directory tree must be updated to the ADR-002 target structure. Step 13 marked this as required.

4. **`CAP-001` not updated** (`.ai-layer/capability/CAP-001-quiz-and-recommendations.md:41`): The Auth Requirements section still reads "None. The app is fully public with no authentication." The three auth-gated endpoints (`POST /itinerary/<dest_id>/save`, `POST /itinerary/<dest_id>/unsave`, `GET /trips`) must be added. Step 13 marked this as required.

5. **`invariants.md` not updated** (`.ai-layer/intent/invariants.md:7-8`): Invariants #1 and #2 must be replaced with the updated constraints from ADR-002 (SQLite only, no external DB; standard email + hashed password, no roles). Until this is done, a fresh session reading the invariants will believe no database and no auth exist.

6. **Login success redirect deviates from plan** (`app/blueprints/auth/routes.py:27`): PLAN-002 Step 9 specifies that a successful login with no `?next` parameter should redirect to `/results`. The code redirects to `url_for("main.landing")` (`/`). This is a minor UX deviation — after logging in, the user is dropped at the homepage rather than returned to their quiz results. Whether to accept this deviation or align with the plan is a product decision, but it must be recorded.

7. **Trips page missing session-empty prompt per plan** (`templates/trips.html` and `app/blueprints/main/routes.py:149-153`): PLAN-002 Step 11 specifies: "show a 'retake quiz' prompt if session is empty" on the `GET /trips` page, for the case where a user visits a saved trip and the session has expired. The `trips` route passes no session state to the template, and the template does not differentiate between "session active" and "session expired" per-card. Each "View itinerary →" link will silently redirect to `/quiz` if the session is empty. The plan noted this as a known limitation but called for a visible prompt on the trips page.

8. **`strftime('%-d')` is Linux-only** (`templates/trips.html:76`): The `%-d` directive (day without leading zero) works on Linux but raises `ValueError` on macOS and Windows. On macOS `'%#d'` is the equivalent. Consider using `{{ trip.saved_at.day }} {{ trip.saved_at.strftime('%b %Y') }}` which is portable.

9. **Spurious `app/templates/auth/` directory**: An empty `app/templates/auth/` directory exists inside the app package. The `create_app()` factory sets `template_folder="../templates"` which correctly resolves to the project-level `templates/` directory, so Flask will never use `app/templates/`. This dead directory should be removed to avoid confusion.

---

## New Debt Identified

- **TD-008: `error.html` missing for `AppError` handler** — `app/__init__.py:43` references a template that does not exist. Any `AppError` raise causes a secondary 500 from `TemplateNotFound`. Severity: Medium.
- **TD-009: Open redirect in `?next` validation** — `app/blueprints/auth/routes.py:25` — `startswith("/")` does not exclude `//evil.com`. Severity: Medium (requires user interaction to exploit, but is a real phishing vector).
- **TD-010: `strftime('%-d')` platform-specific** — `templates/trips.html:76` — will raise `ValueError` on macOS and Windows dev environments. Severity: Low.
- **TD-011: Flask-Migrate not in place** — `db.create_all()` is used for schema init. Any future schema change requires either dropping and recreating the database or a manual migration. Noted in plan as future debt; carrying forward explicitly.

---

## Deployment Notes

- Run `pip install -r requirements.txt` to install `Flask-SQLAlchemy==3.1.1` and `Flask-Login==0.6.3` if not already installed.
- Entry point is `python3 run.py` (or `flask run` with `FLASK_APP=run.py`). The old `app.py` entry point no longer exists.
- `instance/wanderly.db` is created automatically on first startup via `db.create_all()`. It is covered by `.gitignore` (`instance/` and `*.db` entries).
- `SECRET_KEY` should be set as an environment variable before any deployment. The default fallback `"dev-only-change-in-production"` in `config.py:5` must not be used in production.
- `DATABASE_URL` env var overrides the default SQLite path if set (e.g. for a different SQLite file location). Not required for local dev.
