# UX Principles

These apply to all user-facing surfaces. They override surface-specific plans where they conflict.

## 1. One question at a time
Each quiz step asks exactly one thing. Never combine questions on a single step. If a step starts feeling crowded, split it.

## 2. Immediate visual feedback for selections
Any card selection, tag toggle, or slider change must update visually within 150ms. Users should never wonder if their tap registered.

## 3. Answers must survive a Back navigation
A user pressing Back on step 6 should not lose their step 5 answer. Currently this is not implemented — inputs reset on navigation. This is known debt (see `state/tech-debt.md`).

## 4. Progress is always visible
The progress bar in the quiz header is the user's anchor. It must always reflect `step / total` accurately.

## 5. Match percentage is the headline number
On the results page, the match % is the first piece of data a user reads for each card. It must be visually dominant and never absent.

## 6. Cost estimates are clearly approximate
Whenever a cost figure is shown (estimated total on results, cost breakdown on itinerary), it must be framed as an estimate. Never present a number as a precise quote.

## 7. The path forward is always obvious
Every page has exactly one primary action. Landing → "Get started". Quiz step → "Continue" / "See my results". Results → per-card "View itinerary". Itinerary → "Back to results". No dead ends.

## 8. No confirmation dialogs
The flow is low-stakes and reversible. Don't ask "Are you sure?" before navigating. The quiz can be retaken from the results page at any time.

## 9. No image assets
The current design uses emoji, SVG icons, and CSS gradients only. Do not introduce raster images (PNG/JPG) as design artifacts or page content. This keeps the app dependency-free and fast-loading.
