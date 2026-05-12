# Design Layer

This layer documents the visual language and surface-level decisions for Wanderly.

## Files

- `tokens.md` — semantic design tokens: colours, typography, spacing, motion
- `components/` — reusable widget specifications (one file per component concept)
- `DDR-NNN-slug.md` — layout and interaction decisions for specific UI surfaces

## Conventions

- Tokens are referenced by name (e.g. `color-primary`) not by raw value (`#534AB7`). Use the token name in DDRs and component specs.
- Component specs describe structure and behaviour, not pixel measurements.
- DDRs document *why* a surface looks the way it does. If you're changing an interaction model, write a DDR first.
- Do not create mockup images or screenshots as design artifacts (UX Principle #9).
