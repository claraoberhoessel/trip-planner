# Plan: Application Factory, Blueprints, and Auth
Initiative: 2 | Slug: app-factory-auth | Status: APPROVED
Date: 2026-05-12 | ADR: ADR-002-app-factory-and-auth.md

## Context

The current `app.py` is a ~120-line monolith with no auth, no user model, and no database. This initiative refactors it to a Blueprint + factory structure and adds register/login/logout with Flask-Login and SQLite. The structural refactor is a prerequisite for cleanly adding Flask-Login; both are done in one initiative.

Inspired by BookKeeping's pattern: thin controllers (parse input → call service → return response), auth service with no HTTP types, error handler abstraction.

## Scope

**In scope:**
- Application factory (`create_app()`)
- Two blueprints: `main_bp`, `auth_bp`
- Config class with environment variable loading
- Custom `AppError` exception + 404/500 error handlers (fixes TD-007, TD-006)
- User model (email + hashed password, SQLite via Flask-SQLAlchemy)
- `SavedTrip` model (links user → destination_id + quiz answers JSON)
- Auth routes: `GET/POST /auth/register`, `GET/POST /auth/login`, `GET /auth/logout`
- Auth service layer (`app/blueprints/auth/service.py`) — no Flask types
- `POST /itinerary/<dest_id>/save` → `@login_required` (the only protected endpoint)
- `GET /trips` → `@login_required` — saved trips list page
- Auth templates: `login.html`, `register.html` (matching Wanderly's visual language)
- Saved trips template: `trips.html`
- "Save this trip" button on `itinerary.html`; "My Trips" nav link when logged in
- Landing page nav: "Log In" + "Get Started" CTAs (no account required to start quiz)
- `db.create_all()` for schema init (no Flask-Migrate; noted as future debt)
- Updated `requirements.txt`
- `run.py` entry point

**Out of scope:**
- `@login_required` on `/results` or `/itinerary/<dest_id>` — the full quiz flow is public
- Email verification
- Password reset flow
- Any changes to `services/`, `utils/`, or `data/`

## Implementation Steps

### Phase 1 — Structural Refactor

- [ ] **Step 1**: Create package structure
  - Create `app/`, `app/blueprints/`, `app/blueprints/main/`, `app/blueprints/auth/`, `app/models/`
  - Create `app/__init__.py` with `create_app()` stub
  - Create `app/extensions.py` with `db = SQLAlchemy()` and `login_manager = LoginManager()`
  - Create `run.py` entry point
  - Add `instance/` and `instance/*.db` to `.gitignore` (create `.gitignore` if absent)

- [ ] **Step 2**: Config class
  - Create `app/config.py` with `Config` base class and `DevelopmentConfig`
  - Move `SECRET_KEY` to config (reads from `os.environ`, no hardcoded fallback in production)
  - Add `SQLALCHEMY_DATABASE_URI` pointing to `instance/wanderly.db`
  - Add `SQLALCHEMY_TRACK_MODIFICATIONS = False`

- [ ] **Step 3**: Error handling
  - Create `app/exceptions.py` with `AppError(Exception)` class (status_code, message)
  - Register `@app.errorhandler(AppError)` in `create_app()`
  - Register `@app.errorhandler(404)` and `@app.errorhandler(500)` with on-brand templates
  - Create `templates/404.html` and `templates/500.html`
  - Resolves TD-007

- [ ] **Step 4**: Main blueprint
  - Create `app/blueprints/main/__init__.py` defining `main_bp = Blueprint('main', __name__)`
  - Create `app/blueprints/main/routes.py` — move all existing routes from `app.py` verbatim
  - Import and register `main_bp` in `create_app()`
  - Delete old `app.py`
  - Verify: `flask run` via `run.py` should serve all existing pages unchanged

### Phase 2 — Database + User Model

- [ ] **Step 5**: Add dependencies
  - Add `Flask-Login==0.6.3` and `Flask-SQLAlchemy==3.1.1` to `requirements.txt`
  - Run `pip install -r requirements.txt` in `.venv`

- [ ] **Step 6**: User and SavedTrip models
  - Create `app/models/__init__.py`
  - Create `app/models/user.py` with `User(db.Model, UserMixin)`:
    ```python
    id            Int PK autoincrement
    email         String(256) unique not null
    password_hash String(256) not null
    created_at    DateTime default utcnow
    saved_trips   relationship → SavedTrip (backref)
    ```
  - Implement `set_password(password)` and `check_password(password)` methods using `werkzeug.security`
  - Create `app/models/saved_trip.py` with `SavedTrip(db.Model)`:
    ```python
    id               Int PK autoincrement
    user_id          Int FK user.id not null
    destination_id   String(64) not null   # e.g. "lisbon"
    destination_name String(256) not null  # e.g. "Lisbon, Portugal"
    answers_json     Text not null         # JSON-serialised quiz answers dict
    saved_at         DateTime default utcnow
    ```
  - `SavedTrip.answers` property: deserialises `answers_json` on read

- [ ] **Step 7**: Wire extensions
  - In `create_app()`: call `db.init_app(app)`, `login_manager.init_app(app)`
  - Set `login_manager.login_view = 'auth.login'`
  - Set `login_manager.login_message` to a Wanderly-branded message (e.g. "Log in to save this trip.")
  - Implement `@login_manager.user_loader` callback using `User.query.get(user_id)`
  - Call `db.create_all()` inside an app context in `create_app()`. SQLAlchemy's `create_all()` is a no-op for tables that already exist — it is safe to call on every startup and will not overwrite existing data.

### Phase 3 — Auth Routes and Service

- [ ] **Step 8**: Auth service
  - Create `app/blueprints/auth/service.py`
  - `register_user(email: str, password: str) -> User` — checks for duplicate email, hashes password, creates and commits User, returns the `User` ORM object, or raises `AppError(409, "email already registered")`
  - `authenticate_user(email: str, password: str) -> User` — looks up user by email, checks password hash, returns `User` or raises `AppError(401, "invalid credentials")`
  - **No Flask HTTP types**: no `flask.request`, `flask.session`, `flask.Response`, or `flask.redirect`. The service imports `db` from `app.extensions` (a database concern, not an HTTP concern) and `User` from `app.models.user`. `login_user()` / `logout_user()` are called in the route, not the service.

- [ ] **Step 9**: Auth blueprint + routes
  - Create `app/blueprints/auth/__init__.py` defining `auth_bp = Blueprint('auth', __name__, url_prefix='/auth')`
  - Create `app/blueprints/auth/routes.py`:
    - `GET /auth/login` → render `auth/login.html`
    - `POST /auth/login` → validate input → call `authenticate_user()` → `login_user()` → redirect to `next` or `/results`
    - `GET /auth/register` → render `auth/register.html`
    - `POST /auth/register` → validate input → call `register_user()` → `login_user()` → redirect to `/`
    - `GET /auth/logout` → `logout_user()` → redirect to `/`
  - On `POST /auth/login` success: redirect to `request.args.get('next')` if present and safe (starts with `/`), else redirect to `/results`
  - On `POST /auth/register` success: `login_user()` then redirect to `/`
  - Register `auth_bp` in `create_app()`

- [ ] **Step 10**: Auth templates
  - Create `templates/auth/login.html` — Wanderly-branded login form (email + password, link to register)
  - Create `templates/auth/register.html` — Wanderly-branded register form (email + password + confirm, link to login)
  - Both templates: `hero-gradient` header with Wanderly logo, centered card layout, `color-primary` submit button, inline form validation errors rendered server-side via Jinja2 (not JS-only)
  - Forms must POST without JavaScript enabled — all validation errors are returned as a re-rendered template with error context, never via JS alerts only (Principle #5)
  - No new CSS framework — Tailwind CDN same as existing templates, same token set from `design/tokens.md`

### Phase 4 — Save Trip Feature and Nav

- [ ] **Step 11**: Save trip endpoints (in `main_bp`)
  - `POST /itinerary/<dest_id>/save` → `@login_required`
    - Reads `session["answers"]`, loads destination from destinations.json
    - Checks if user already saved this dest (no duplicates — return 200 if already saved)
    - Creates `SavedTrip(user_id=current_user.id, destination_id=dest_id, destination_name=dest["name"] + ", " + dest["country"], answers_json=json.dumps(answers))`
    - Commits and redirects back to `GET /itinerary/<dest_id>` with a flash message "Trip saved!"
  - `POST /itinerary/<dest_id>/unsave` → `@login_required`
    - Deletes the SavedTrip for `(current_user.id, dest_id)` if it exists
    - Redirects back to itinerary with flash message "Trip removed."
  - `GET /trips` → `@login_required`
    - Loads all `SavedTrip` records for `current_user`
    - Renders `trips.html` with the list; each entry links to `GET /itinerary/<dest_id>` (session answers may no longer exist — show a "retake quiz" prompt if session is empty)
  - All other routes remain fully public (no `@login_required`)

- [ ] **Step 12**: Template updates
  - `itinerary.html`: add "Save this trip" button
    - If `current_user.is_authenticated` and trip not yet saved: show filled "Save this trip" POST button
    - If `current_user.is_authenticated` and trip already saved: show "Saved ✓" + "Remove" button
    - If not logged in: show "Save this trip" button that links to `/auth/login?next=/itinerary/<dest_id>`
    - Flash message display area (success / info)
  - `landing.html`: update hero CTAs
    - Primary CTA: "Get Started — it's free" → `/quiz` (unchanged, stays public)
    - Secondary CTA: change existing "See how it works" anchor to **"Log In"** → `/auth/login` (visible only when `not current_user.is_authenticated`)
    - When logged in: show "My Trips" → `/trips` instead of "Log In"
  - All four existing templates (`landing.html`, `quiz.html`, `results.html`, `itinerary.html`): update the nav bar
    - Not logged in: show "Log In" link → `/auth/login` and "Sign Up" link → `/auth/register`
    - Logged in: show user email (truncated) + "My Trips" link → `/trips` + "Log Out" link → `/auth/logout`
  - Create `templates/trips.html` — Wanderly-branded saved trips list (same visual style as results page)
  - Flash messages: use Flask's `get_flashed_messages()` — a small dismissible banner under the nav, styled with `color-primary-light`

### Phase 5 — Cleanup and State Updates

- [ ] **Step 13**: Update state files
  - Update `state/deployment.md` — add Flask-Login + Flask-SQLAlchemy to deps, add `SQLALCHEMY_DATABASE_URI` env var, note `instance/wanderly.db` location
  - Update `architecture/data-model.md` — add User model schema (id, email, password_hash, created_at)
  - Update `architecture/OVERVIEW.md` — add auth blueprint to system map, add `/auth/*` routes to routes table, update directory tree
  - Update `capability/CAP-001-quiz-and-recommendations.md` — add `POST /itinerary/<dest_id>/save`, `POST /itinerary/<dest_id>/unsave`, and `GET /trips` as new endpoints; note these three require auth; `/results` and `/itinerary/<dest_id>` remain public
  - Update `intent/invariants.md` — remove Invariants #1 and #2 ("No database" and "No user accounts") and replace with updated invariants that reflect the new auth model (SQLite only, no external DB server; one user table only)
  - Mark TD-007 and TD-006 resolved in `state/tech-debt.md`
  - Smoke test: start app → complete quiz as anonymous user → view itinerary → click "Save this trip" → redirect to login → register → redirect back to itinerary → trip saved → visit `/trips` → trip listed

## Open Questions

All open questions resolved:

1. ~~Protected routes~~ → **Decided**: quiz, results, and itinerary are fully public. Only `POST /itinerary/<dest_id>/save`, `POST /itinerary/<dest_id>/unsave`, and `GET /trips` require login.

2. ~~`db.create_all()` vs migrations~~ → **Decided**: use `db.create_all()`. Flask-Migrate noted as future debt in `tech-debt.md`.

3. **Saved trip linking**: When a logged-in user saves a trip, the current `session["answers"]` is serialised as JSON into `SavedTrip.answers_json`. If the user visits `/trips` and clicks back to an itinerary, the itinerary route reads `session["answers"]` as usual — if the session has expired, the page will redirect to the quiz. A future enhancement could reload answers from `SavedTrip.answers_json` into the session. Out of scope here.

## Risks

- **Circular imports**: The classic Flask trap. Mitigated by the `extensions.py` pattern (extensions are created without an app, bound later in `create_app()`). All blueprint imports happen inside `create_app()`, not at module level.
- **SQLite in production**: SQLite has no concurrent write support. Acceptable for a single-user dev/demo app. Not acceptable if deployed publicly. Noted in deployment.md.
- **`instance/wanderly.db` in version control**: Must be added to `.gitignore`. Step 1 should create `.gitignore` if not present.
