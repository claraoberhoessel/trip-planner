# Design Tokens

Wanderly uses Tailwind CSS (CDN) with a custom theme extension. Raw values are defined inline in each template's `tailwind.config` block. Tokens below are the semantic names used throughout DDRs and component specs.

## Colour

| Token | Tailwind class prefix | Raw value | Usage |
|---|---|---|---|
| `color-primary` | `primary` | `#534AB7` | Primary actions, progress, selected states |
| `color-primary-dark` | `primary-dark` | `#3f389a` | Hover state on primary buttons |
| `color-primary-light` | `primary-light` | `#ede9ff` | Tinted backgrounds, selected card fills |
| `color-hero-start` | — | `#1a0a4a` | Hero gradient start (dark navy) |
| `color-hero-mid` | — | `#2d1b8a` | Hero gradient midpoint |
| `color-surface` | `white` | `#ffffff` | Card and page backgrounds |
| `color-bg` | `gray-50` | `#f9fafb` | Page background |
| `color-border` | `gray-100`/`gray-200` | `#f3f4f6`/`#e5e7eb` | Card borders, dividers |
| `color-text-primary` | `gray-900` | `#111827` | Body text |
| `color-text-secondary` | `gray-500` | `#6b7280` | Subtext, descriptions |
| `color-text-muted` | `gray-400` | `#9ca3af` | Labels, captions |

## Typography

| Token | Tailwind classes | Usage |
|---|---|---|
| `type-display` | `text-5xl md:text-7xl font-extrabold` | Hero headline |
| `type-heading-1` | `text-4xl font-extrabold` | Page title (results, itinerary) |
| `type-heading-2` | `text-3xl font-bold` | Section headings, question titles |
| `type-heading-3` | `text-xl font-bold` | Card headings |
| `type-body` | `text-base` (default) | Body copy |
| `type-label` | `text-sm font-semibold uppercase tracking-wide` | Section labels, step counters |
| `type-caption` | `text-xs` / `text-sm text-gray-400` | Meta info, counts |

Font family: **Inter** (Google Fonts, weights 300–800).

## Shape & Radius

| Token | Tailwind class | Usage |
|---|---|---|
| `radius-pill` | `rounded-full` | Buttons, tags, badges |
| `radius-card-lg` | `rounded-3xl` | Feature cards, quiz answer cards |
| `radius-card` | `rounded-2xl` | Standard cards (results, select-cards) |
| `radius-sm` | `rounded-lg` | Icons, small elements |

## Elevation

| Token | Tailwind class | Usage |
|---|---|---|
| `shadow-card` | `shadow-sm` | Resting card state |
| `shadow-card-hover` | `0 20px 40px rgba(83,74,183,0.15)` | Card on hover (custom) |
| `shadow-cta` | `shadow-xl` / `shadow-2xl` | CTA buttons |

## Motion

| Token | Definition | Usage |
|---|---|---|
| `motion-fade-in-up` | `opacity 0→1, translateY 24px→0, 0.7s ease` | Landing page entry animation |
| `motion-slide-in` | `opacity 0→1, translateX 30px→0, 0.35s ease` | Quiz step entry |
| `motion-fade-up` | `opacity 0→1, translateY 20px→0, 0.5s ease` | Results/itinerary cards |
| `motion-float` | `translateY 0 ↔ -12px, 4s ease-in-out infinite` | Landing hero badges |
| `motion-progress` | `width transition 0.5s cubic-bezier(.4,0,.2,1)` | Quiz progress bar |
| `motion-card-hover` | `translateY -4px, 0.2s ease` | Card lift on hover |
| `motion-selection` | `border-color + background, 0.15s ease` | Select-card / tag selection |

## Hero Gradient

```css
background: linear-gradient(135deg, #1a0a4a 0%, #2d1b8a 40%, #534AB7 100%);
```
Used on: landing hero section, CTA banner, (not used on quiz/results/itinerary pages).
