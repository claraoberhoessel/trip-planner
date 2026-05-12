# Initiative Log

Next initiative number: **6**

## Initiative History

| N | Slug | Tier | Status | Summary |
|---|---|---|---|---|
| 1 | initial-build | Architecture | COMPLETE | Full initial implementation: Flask app, 10-step quiz, scoring engine, recommender, itinerary builder, route planner, 30-destination dataset, all four templates. AI layer initialised from existing codebase on 2026-05-12. |
| 2 | app-factory-auth | Architecture | COMPLETE |
| 3 | fix-tag-pill-double-trigger | Fix | COMPLETE |
| 5 | quiz-expansion | Behavior | COMPLETE | Expand quiz from 10 to 12 questions: Q5 travel style → multi-select; Q9 activities + 7 new tags; replace Q10 trip_mode with explicit month picker; add Q11 climate; add Q12 vibe. Built before Gemini initiative. |
| 4 | gemini-recommendations | Architecture | APPROVED | Replace static JSON scoring + template itinerary with Gemini 1.5 Flash API calls. Static fallback retained. AI destinations stored in session so itinerary route can resolve them. | `templates/quiz.html` steps 7 + 9: removed `onclick` from tag-pill labels, replaced `toggleTag` with a `change` listener on checkboxes. Label double-trigger caused visual state to toggle on then immediately back off. | Refactor to application factory + blueprints; added Flask-Login auth with SQLite User + SavedTrip models, register/login/logout routes. Quiz flow fully public; only save/unsave/trips require login. |
