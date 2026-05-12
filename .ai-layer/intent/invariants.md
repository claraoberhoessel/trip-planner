# Invariants

These constraints are non-negotiable. Every initiative must respect them.

## Data & State

1. **SQLite only, one schema.** Destination data lives in `data/destinations.json`. User and trip data lives in `instance/wanderly.db` (SQLite, two tables: `user`, `saved_trip`). No external database server. *(Updated Initiative 2 — previously "No database".)*
2. **Standard email + password auth only.** One user table, no roles, no tenants, no OAuth, no API keys. *(Updated Initiative 2 — previously "No user accounts".)*
3. **Session is the primary state channel for quiz answers.** Quiz answers are stored in `session["answers"]` and passed to services as a plain dict. `SavedTrip.answers_json` is a persistence snapshot, not a live state source.

## Architecture

4. **Blueprint + Service layers. No skipping.** Controllers are Flask Blueprint routes (`app/blueprints/*/routes.py`). They parse input and call one service. Services (`services/`, `app/blueprints/auth/service.py`) contain all business logic and have no Flask HTTP types. `utils/` holds pure functions. *(Updated Initiative 2 — previously referenced `app.py` as the single controller.)*
5. **Controllers parse input, call one service or one model operation, return a response.** No scoring logic, no data loading beyond session reads, no business rules in route files.
6. **Services have no Flask HTTP types.** `services/*.py` and `app/blueprints/auth/service.py` must not import `flask.request`, `flask.session`, or `flask.Response`. They receive plain Python types and return plain Python types or ORM objects.
7. **`utils/scoring.py` is a pure module.** It takes dicts, does math, returns values. No side effects, no I/O.

## Frontend

8. **No JavaScript framework.** All interactivity is vanilla JS in `<script>` blocks within the Jinja2 templates. No React, Vue, or bundler.
9. **Tailwind CSS via CDN only.** No build step, no npm, no PostCSS. The CDN script tag is the only way Tailwind is loaded.
10. **No static asset pipeline.** `static/css/` and `static/js/` exist but are empty. Styles go inline in templates or via Tailwind utility classes.

## Scoring

11. **Scores are 0–100.** `score_destination()` must always return `round(min(score, 100))`. Never return a negative or >100 value.
12. **Weights must sum to 100.** The `WEIGHTS` dict in `utils/scoring.py` must always total exactly 100. Any rebalancing must keep this invariant.

## Scope

13. **European destinations only.** `data/destinations.json` contains only European cities (plus Marrakech as the one near-European outlier). Do not add non-European destinations without revisiting the product scope.
14. **30-destination dataset.** Adding destinations requires updating `data/destinations.json` and verifying all required fields are present.
