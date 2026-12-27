# SCI Glass — Design System

**Identity:** School of Computing & Informatics · Albukhary International University. `SCI Connect` is a provisional product name configurable in system settings, not an assertion of official approval.

## Authentic source

The original SCI mark in `static/assets/sci-logo.png` is a direct copy of `site/assets/sci-logo.png` from the attached SCI Awards 2026 V30 ceremony package. **It is not AI-recreated, recolored or distorted.** SCI Awards' ceremony startup, palm activation, video, music and operator controls are not part of this web app.

## Tokens

| Purpose | Token | Value |
|---|---|---|
| Primary ink | `--ink` | `#14291E` |
| Deep forest | `--forest` | `#237346` |
| SCI green | `--green` | `#49A96B` |
| Mint | `--mint` | `#CAF3D6` |
| Pearl foundation | `--pearl` | `#F5FAF6` |
| Fine dividers | `--line` | `#DAEAE0` |
| Muted copy | `--muted` | `#718477` |
| Destructive | `--red` | `#C83E42` |
| Card white | `--white` | `#FFFFFF` |

Fonts are **DM Sans** for UI and **Manrope** for display, with built-in Segoe UI fallback. Icons are inline stroke SVGs in a consistent line style and no external icon-kit dependency. Content is primarily 12–14px in admin tables and 14–16px in public editorial sections.

## Usage rules

- Light mode default. Ivory/pearl foundation, fine green borders, white readable table surfaces.
- Large 76px public hero and diffused dimensional logo; no ceremony's sound/video/palm animation.
- Glass translucency on top navigation and floating/public hero components; operational forms and tables use opaque white for contrast.
- Corner radius 10–16px operational, 20–30px on hero/featured elements.
- Focus-visible green ring, keyboard navigation, `prefers-reduced-motion` handling, status labels paired with colors.
- No invented university photographs. Placeholder abstract activity gradients use labeled activity categories rather than claiming genuine event images.
- Layout breakpoints: 1200, 950, 700 CSS pixels; mobile sidebar drawer and horizontally scrollable tables.

## Reusable UI patterns

- `publicLayout()` with public header, navigation and footer.
- `appLayout()` with role-aware sidebar, top navigation and content region.
- `activityForm()` used by both create and edit.
- `activityDetail()`, `clubDetail()`, `actCard()`, `clubCard()`, `cardTable()`, `metric()`, `status()` and shared form field helpers.
- All user inputs submit to API routes. No purely cosmetic save buttons, fake exports or demo count literals.
