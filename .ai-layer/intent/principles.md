# Design Principles

These guide technical decisions across all initiatives.

## 1. Simplicity over scalability
This is a single-user, no-DB, no-auth web app. Don't introduce abstractions (ORMs, service registries, message queues) that solve problems this project doesn't have.

## 2. Data drives recommendations, not magic
The scoring algorithm is transparent and deterministic. Every match percentage can be explained by the weights in `utils/scoring.py`. Resist the urge to add opaque ML models unless the dataset grows dramatically.

## 3. The quiz is the product
Every other page exists to deliver on the promise of the quiz. If a change makes the quiz slower, longer, or more confusing, it's a regression — even if the downstream pages improve.

## 4. No booking, no money
Wanderly shows estimates and suggestions. It never facilitates a transaction. Cost breakdowns are approximations, not quotes. Always present them as "estimated" or "approximate".

## 5. Progressive enhancement
The core flow (quiz → results → itinerary) must work without JavaScript. JS enhances it (sliders, card selection, autocomplete) but the form submits via POST even if JS fails.

## 6. One template per page, no partials
Templates are self-contained HTML files. Avoid Jinja2 `{% include %}` or `{% extends %}` unless the shared markup is used in 3+ templates. Duplication is acceptable at this scale.
