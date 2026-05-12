# Component Specifications

One file per reusable UI concept. Components are described in terms of structure, state, and behaviour — not pixel values.

## Current Components

- `select-card.md` — single-choice card used in quiz steps 4, 5, 6, 8, 10
- `tag-pill.md` — multi-select toggle tag used in quiz steps 7, 9

## Authoring Conventions

- Name components after the domain concept, not the CSS class.
- Describe: structure (what's inside), states (default, hover, selected, disabled), behaviour (what triggers state changes).
- Reference tokens from `design/tokens.md` by name, not raw value.
- Do not describe animation keyframes inline — reference the token name from `tokens.md`.
