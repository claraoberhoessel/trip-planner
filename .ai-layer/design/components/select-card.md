# Component: Select Card

A tappable card used for single-choice selection in quiz steps.

## Structure

- Container: `radius-card` (`rounded-2xl`), `shadow-card`, 2px border (`color-border`)
- Optional: large emoji icon (top, text-3xl–5xl)
- Label: bold text (`type-heading-3` or smaller)
- Optional: description text (`type-caption`, `color-text-secondary`)
- Check icon: SVG checkmark, `color-primary`, hidden by default, revealed on selection

## States

| State | Border | Background | Text | Check icon |
|---|---|---|---|---|
| Default | `color-border` (`gray-200`) | `color-surface` | `color-text-primary` | Hidden (opacity: 0) |
| Hover | `color-primary` | `color-primary-light` | `color-primary` | Hidden |
| Selected | `color-primary` | `color-primary-light` | `color-primary` | Visible (opacity: 1) |

Transition: `motion-selection` (border-color + background, 0.15s ease).

## Behaviour

- Clicking a card calls a JS function (`selectStyle`, `selectPace`, `selectAcc`, `selectMode`, `selectGroup`) that:
  1. Removes `.selected` from all sibling cards in the group
  2. Adds `.selected` to the clicked card
  3. Sets a hidden `<input type="hidden">` value so the form can submit
- Only one card can be selected per group at a time (radio behaviour).
- The JS selection is required — the form will not submit without it for required steps.

## Used In

- Quiz step 4: group type (solo/couple/family/friends)
- Quiz step 5: travel style (beach/city/nature/culture/adventure)
- Quiz step 6: pace (relaxed/balanced/packed)
- Quiz step 8: accommodation (hostel/hotel/airbnb/luxury)
- Quiz step 10: trip mode (single/hopping)
