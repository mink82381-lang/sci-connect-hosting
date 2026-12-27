# SCI Connect V2 — SCI Glass Motion UI Handoff

**Date:** 22 November 2026  
**Scope:** Visual and interaction redesign of the existing independent SCI Connect V1 application. The core FastAPI routes, SQLite schema, role-based workflows, authenticated records and official report exports remain unchanged.

## Design rationale

The V1 screenshot showed a conventional left-title/right-flat-logo composition. The new homepage uses a cinematic editorial composition inspired by the supplied overlapping-card reference: a central emblem, layered active activity panels at left and right, deep near-black forest-green backdrop, restrained mint illumination and a distinctive opening narrative. The dark visual story applies to the public-facing landing experience. Student/admin productivity screens remain light and readable with a deeper-green navigation shell.

## True 3D logo implementation

`static/hero3d.js` renders **volumetric WebGL geometry**, rather than tilting a logo image. The mesh reproduces SCI's two diagonal strokes, annular lower roundel and upper dot, with separate front/back/side geometry, modeled thickness, bright face materials, darker sides, specular highlights and directional lights. The same approximate geometry is exported as `static/assets/sci-logo-extruded.obj` with `sci-logo-extruded.mtl` for optional design software use.

- Automatic 360° rotation with restrained hover pitch.
- Drag horizontally on the logo to rotate it.
- Pause/resume button handles both WebGL and fallback animation.
- Intersection visibility and page visibility pause unnecessary rendering.
- Reduced-motion mode draws an initial static WebGL pose and permits opt-in animation.
- The original SCI logo PNG is the fallback if WebGL is unavailable.
- This is self-contained, with no external Three.js CDN or JavaScript build step.

## Homepage sequence

1. **Institutional masthead:** original SCI logo, school name and public navigation.
2. **Cinematic opening:** manifesto headline, real rotating 3D emblem and four overlapping live-activity cards. Cards are linked to published activity pages; placeholders link to genuine discovery routes.
3. **SCI at a glance:** three metrics fetched from the existing `/api/public/home` endpoint. Demo data are clearly labeled.
4. **Activity journal:** approved published activities, dynamically loaded via current API.
5. **3ZERO mission:** three linked cluster cards — Zero Poverty, Zero Unemployment and Zero Net Carbon.
6. **People behind progress:** dynamic club directory preview.
7. **Connected workflow call-to-action:** explain Submit → Review → Discover → Report and enter the existing workspace.

## Internal UI refinements

- Dark-green sidebar visual identity with accessible light-selected menu items.
- More editorial heading type rhythm, improved metric treatment, cleaner dashboards.
- Higher-contrast public directory page headers and polished card hover interactions.
- Tighter tables and form surfaces, retaining the existing controls and data semantics.
- Mobile-responsive hero typography, cards, statistics, and stacked 3ZERO section.

## Integration integrity

No Python model, migration, authentication route, export function, file upload route or approval decision was modified in this redesign. Confirm these actions in the live app:

1. Student logs in, creates a 3ZERO draft, selects an authorized club, uploads evidence, submits it.
2. Reviewer logs in, inspects evidence, requests changes or approves.
3. Approved/published record appears on public activities and the relevant club profile.
4. Admin views reports and downloads XLSX/CSV in the two unchanged official schemas.
5. Admin can still manage clubs, memberships, upcoming activities, custom fields, dropdowns, users and settings.

## QA completed here

- `pytest -q tests/` — six API integration tests passed.
- `node tests/ui_render_smoke.cjs` with a local server — 36 route renders passed across public/student/admin.
- HTML/CSS static layout rendered at desktop and 390 px mobile viewport sizes; no mobile horizontal page overflow in the tested snapshot.
- An instrumented WebGL mock successfully exercised mesh construction, animation draw calls (3,192 drawn vertices), and pause/resume interaction.
- **Not verified:** actual GPU-backed WebGL rendering in this sandbox. Headless Chromium is configured without WebGL; browser navigation to localhost is also blocked by administrator policy. Verify real 3D appearance and interactions in Edge or Chrome on Windows before production use.

## Recommended next steps

- Conduct actual device visual QA across Windows/Edge, Chrome, Android and iPhone.
- Verify branding fidelity with the SCI owner and check institutional web publication policies.
- Replace local demo data and accounts before any live deployment.
- Complete deployment hardening, accessibility validation and institutional data governance review.
