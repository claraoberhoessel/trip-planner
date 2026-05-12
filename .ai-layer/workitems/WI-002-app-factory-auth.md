# Work Items: Application Factory, Blueprints, and Auth
Initiative: 2 | Slug: app-factory-auth | Plan: PLAN-002-app-factory-auth.md | Date: 2026-05-12

## Tasks

### Phase 1 — Structural Refactor
- [ ] Step 1: Create package structure + .gitignore (app/, blueprints/, models/, run.py)
- [ ] Step 2: Config class (app/config.py)
- [ ] Step 3: Error handling (app/exceptions.py, 404.html, 500.html)
- [ ] Step 4: Main blueprint (app/blueprints/main/routes.py, move routes from app.py)

### Phase 2 — Database + User Model
- [ ] Step 5: Add Flask-Login + Flask-SQLAlchemy to requirements.txt
- [ ] Step 6: User + SavedTrip models (app/models/)
- [ ] Step 7: Wire extensions in create_app()

### Phase 3 — Auth Routes and Service
- [ ] Step 8: Auth service (app/blueprints/auth/service.py)
- [ ] Step 9: Auth blueprint + routes (app/blueprints/auth/routes.py)
- [ ] Step 10: Auth templates (login.html, register.html)

### Phase 4 — Save Trip Feature and Nav
- [ ] Step 11: Save/unsave endpoints + /trips route
- [ ] Step 12: Template updates (nav, save button, trips.html, 404/500)

### Phase 5 — Cleanup
- [ ] Step 13: Update .ai-layer state files

## Build Notes
- services/ and utils/ stay at project root (no import changes needed in those files)
- app/ package is the new home for all Flask-specific code
- Circular import prevention: extensions.py holds bare db/login_manager objects; blueprints imported inside create_app() only
