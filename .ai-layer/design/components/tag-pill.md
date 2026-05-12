# Component: Tag Pill

A toggleable pill used for multi-select answers in quiz steps.

## Structure

- Wrapping `<label>` element (enables native checkbox activation)
- Hidden `<input type="checkbox">` inside the label
- Pill shape: `radius-pill` (`rounded-full`), 2px border, padding `px-5 py-3`
- Text: `type-label`-weight (`font-semibold text-sm`)

## States

| State | Border | Background | Text |
|---|---|---|---|
| Default (unchecked) | `color-border` (`gray-200`) | `color-surface` | `color-text-secondary` |
| Hover | `color-primary` | `color-surface` | `color-primary` |
| Selected (checked) | `color-primary` | `color-primary` | white |

Transition: `motion-selection` (all properties, 0.15s ease).

## Behaviour

- Clicking the label toggles `.selected` CSS class via the `toggleTag()` JS function.
- The underlying checkbox value is submitted with the form (standard multi-value POST).
- Multiple pills can be selected simultaneously (checkbox behaviour).
- No minimum selection required — the form submits even with zero tags selected.

## Important: Double-toggle guard

The `toggleTag()` function only toggles the `.selected` CSS class. It does NOT manually call `.click()` or change `.checked` — that would double-toggle and cancel the native label activation. The visual class and the checkbox state are kept in sync through the native label mechanism.

## Used In

- Quiz step 7: food preferences (seafood/street food/fine dining/vegetarian/local cuisine)
- Quiz step 9: interests/activities (hiking/museums/nightlife/shopping/beaches/temples/wine tasting/local markets/food tours/sunsets/photography/boat tours)
