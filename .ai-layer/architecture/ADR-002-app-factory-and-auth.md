# ADR-002: Application Factory, Blueprints, and Flask-Login Auth
Status: ACCEPTED
Date: 2026-05-12 | Initiative: 2 (PLAN-002-app-factory-auth.md)

## Invariant Overrides

This ADR explicitly overrides two invariants established in `intent/invariants.md` at the time the AI layer was initialised:

- **Invariant #1 ("No database")** → overridden. This initiative introduces SQLite via Flask-SQLAlchemy. The new invariant: SQLite only, no external DB server; one `User` table.
- **Invariant #2 ("No user accounts")** → overridden. This initiative adds registration, login, and logout. The new invariant: standard email + hashed password; no roles; no multi-tenancy.

`intent/invariants.md` will be updated in Step 13 of PLAN-002 to reflect the new constraints.

## Context

The current app is a single-file Flask application (`app.py`) with no auth, no user model, and no database. As the application grows — and specifically to add authentication — three structural changes are needed simultaneously:

1. **Application factory**: Flask-Login, Flask-SQLAlchemy, and other extensions must be initialised *outside* of module scope and attached to an app instance. A monolithic `app.py` makes this awkward; an `create_app()` factory is the standard Python pattern (equivalent to BookKeeping's `createApp()`).

2. **Blueprints**: With auth routes and main app routes co-existing, a single `app.py` becomes hard to navigate. Blueprints provide the same route-grouping benefit as BookKeeping's route modules, without requiring a full framework migration.

3. **Auth**: The app currently has no concept of a logged-in user. Adding auth enables protecting routes, saving trips, and future features like trip history. The BookKeeping project's auth structure — service layer with no HTTP types, controller that only parses input and calls the service, werkzeug-equivalent password hashing — is the direct model.

These three decisions are treated as one ADR because they are structurally coupled: auth requires the factory, the factory motivates blueprints.

## Decision

### 1. Application Factory

Replace the module-level `app = Flask(__name__)` in `app.py` with a `create_app(config=None)` factory function in `app/__init__.py`. All Flask extensions are initialised as bare objects in `app/extensions.py` and bound to the app inside `create_app()`.

Entry point becomes `run.py`:
```python
from app import create_app
app = create_app()
if __name__ == "__main__":
    app.run(debug=True)
```

### 2. Blueprint Structure

Two blueprints:

| Blueprint | Prefix | File | Contents |
|---|---|---|---|
| `main_bp` | `/` | `app/blueprints/main/routes.py` | All existing routes: `/`, `/quiz`, `/quiz/submit`, `/results`, `/itinerary/<dest_id>`, `/api/destinations/search` |
| `auth_bp` | `/auth` | `app/blueprints/auth/routes.py` | `/auth/register`, `/auth/login`, `/auth/logout` |

### 3. Auth Stack

| Concern | Solution | Rationale |
|---|---|---|
| User model | `Flask-SQLAlchemy` + SQLite | No external DB server needed; SQLite file lives at `instance/wanderly.db` |
| Session management | `Flask-Login` | Standard Flask pattern; provides `@login_required`, `current_user`, and session cookies |
| Password hashing | `werkzeug.security.generate_password_hash` / `check_password_hash` | Already a transitive dependency of Flask; no new dep |
| Service layer | `app/blueprints/auth/service.py` | Auth logic in plain functions; no Flask types (no `request`, `session`, `Response`) — mirrors BookKeeping's `auth.service.ts` |
| Error handling | `app/exceptions.py` + `@app.errorhandler` | Custom `AppError(status_code, message)` class; registers 404 and 500 handlers — fixes TD-007 |
| Input validation | Server-side checks in auth routes | Check required fields and constraints before calling service; no extra library |

### 4. Target Directory Structure

```
app/
  __init__.py            ← create_app() factory
  config.py              ← Config / DevelopmentConfig / TestingConfig
  extensions.py          ← db = SQLAlchemy(); login_manager = LoginManager()
  exceptions.py          ← AppError class
  models/
    __init__.py
    user.py              ← User model (id, email, password_hash, created_at)
  blueprints/
    main/
      __init__.py
      routes.py          ← moved from app.py
    auth/
      __init__.py
      routes.py          ← login, register, logout routes
      service.py         ← auth business logic (no Flask types)
  services/              ← unchanged (recommender, itinerary_builder, route_planner)
  utils/                 ← unchanged (scoring)
  templates/
    auth/
      login.html
      register.html
  data/
    destinations.json    ← unchanged
run.py                   ← entry point
requirements.txt         ← + Flask-Login, Flask-SQLAlchemy
instance/                ← auto-created by Flask; contains wanderly.db
```

### 5. Protected Routes

The entire quiz flow — `/`, `/quiz`, `/quiz/submit`, `/results`, `/itinerary/<dest_id>` — is **fully public**. No login required to take the quiz or view recommendations.

Auth gates only the **save action**: `POST /itinerary/<dest_id>/save`, `POST /itinerary/<dest_id>/unsave`, and `GET /trips`. An unauthenticated user clicking "Save this trip" is redirected to `/auth/login?next=/itinerary/<dest_id>` and returns to the itinerary after login.

This decision prioritises the product goal (the quiz is the product) and removes all friction from the core flow. An account adds value (trip persistence) without being a toll gate.

### 6. Data Models

**User:**
```python
class User(db.Model, UserMixin):
    id            = db.Column(db.Integer, primary_key=True)
    email         = db.Column(db.String(256), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    saved_trips   = db.relationship('SavedTrip', backref='user', lazy=True)
```

**SavedTrip:**
```python
class SavedTrip(db.Model):
    id               = db.Column(db.Integer, primary_key=True)
    user_id          = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    destination_id   = db.Column(db.String(64), nullable=False)   # e.g. "lisbon"
    destination_name = db.Column(db.String(256), nullable=False)  # e.g. "Lisbon, Portugal"
    answers_json     = db.Column(db.Text, nullable=False)          # JSON-serialised quiz answers
    saved_at         = db.Column(db.DateTime, default=datetime.utcnow)
```

No roles, no tenants. The `answers_json` column stores a full snapshot of `session["answers"]` at save time, enabling future re-generation of the itinerary without requiring the session to still be active.

## Consequences

### Positive
- Auth is cleanly isolated; auth service has no HTTP types (matches BookKeeping principle)
- Application factory makes the app testable (can pass test config)
- Blueprints make adding new route groups trivial in future
- TD-007 (no error pages) is resolved
- TD-006 (hardcoded SECRET_KEY) is resolved via config class

### Negative
- All existing templates remain self-contained per Principle #6 — this adds two new auth templates (`login.html`, `register.html`) but does not require Jinja2 extends/include
- `app.py` becomes `app/__init__.py` — any documentation or bookmarks pointing to `app.py` need updating
- Adds two new dependencies (`Flask-Login`, `Flask-SQLAlchemy`)
- SQLite `instance/wanderly.db` must not be committed to version control

### Neutral
- Existing services (`recommender.py`, `itinerary_builder.py`, `route_planner.py`) are unchanged
- `utils/scoring.py` is unchanged
- `data/destinations.json` is unchanged
- `templates/` (except new `auth/` subfolder) is unchanged

## Alternatives Considered

**Keep monolithic `app.py` and add auth inline**: Avoids restructuring, but Flask-Login setup with a module-level app object leads to circular import issues. Rejected.

**Use Flask-JWT-Extended (JWT like BookKeeping)**: JWT is appropriate for API-only backends with a separate SPA. This app is server-rendered; session cookies via Flask-Login are the right tool. Rejected.

**Use PostgreSQL**: Overkill for a project with one table and no concurrent writes. SQLite is sufficient. Rejected.

**Full ORM (Flask-SQLAlchemy) vs raw sqlite3**: Flask-SQLAlchemy adds `db.create_all()`, migrations, and model-level methods that save significant boilerplate. The BookKeeping project's raw SQL approach is justified by its complexity; this project has one table. Flask-SQLAlchemy accepted.
