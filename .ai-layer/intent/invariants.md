# Invariants

These constraints are non-negotiable. Every initiative must respect them.

## Data & State

1. **No database.** Destination data lives in `data/destinations.json`. Quiz state lives in a Flask server-side session. There is no persistent user data.
2. **No user accounts.** There is no authentication, registration, or login. The app is fully anonymous.
3. **Session is the only state channel.** Quiz answers are stored in `session["answers"]` and passed to services as a plain dict. Nothing else carries state between requests.

## Architecture

4. **Two active layers: Controller (`app.py`) → Services (`services/`).** `utils/` holds pure functions with no Flask dependencies. Do not introduce additional layers without an ADR.
5. **Controllers parse input, call one service, return a response.** No scoring logic, no data loading, no business rules in `app.py`.
6. **Services have no Flask types.** `services/*.py` must not import `flask.request`, `flask.session`, or `flask.Response`. They receive plain dicts and return plain dicts.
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
