# Deployment

Last updated: 2026-05-12

## Runtime

- **Language:** Python 3.14 (via `.venv`)
- **Framework:** Flask 3.0.3
- **WSGI:** Flask dev server (`python app.py` or `flask run`) — no production WSGI configured

## Dependencies

Defined in `requirements.txt`:
```
Flask==3.0.3
Werkzeug==3.0.3
Jinja2==3.1.4
Flask-SQLAlchemy==3.1.1
Flask-Login==0.6.3
```

Install: `pip install -r requirements.txt` (or activate `.venv` first).

## Environment Variables

| Variable | Required | Default | Notes |
|---|---|---|---|
| `SECRET_KEY` | No (Yes for prod) | `"trip-planner-dev-key-2024"` | Flask session signing key. Must be set to a strong random value before any deployment. |

## Environment Variables

| Variable | Required | Default | Notes |
|---|---|---|---|
| `SECRET_KEY` | No (Yes for prod) | `"dev-only-change-in-production"` | Flask session signing key. Must be a strong random value before any deployment. |
| `DATABASE_URL` | No | `sqlite:///wanderly.db` | SQLAlchemy DB URI. DB file created at `instance/wanderly.db`. |

## Running Locally

```bash
# Activate venv
source .venv/bin/activate

# Run dev server (entry point is now run.py, not app.py)
python3 run.py
# or
flask --app run run
```

App available at `http://localhost:5000`.

## Static Assets

- `static/css/` — empty, no custom CSS files
- `static/js/` — empty, no custom JS files
- All styles: Tailwind CSS CDN (`https://cdn.tailwindcss.com`)
- All fonts: Google Fonts CDN (Inter)
- No build step required.

## Data Files

- `data/destinations.json` — must be present at runtime. Not a database — loaded from disk on each request.

## No Deployment Target

No production deployment is currently configured (no Heroku Procfile, no Docker, no gunicorn). The app runs in dev mode only.
