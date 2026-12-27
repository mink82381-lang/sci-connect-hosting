# SCI Connect V3.1 — Changelog

**Starting point:** unchanged V3 FastAPI/SQLite application and school identity assets.

## Added

- Emotion-aware, self-contained SCI Bot FAQ widget visible throughout the website. Six optimized transparent mascot states, quick prompts, role-aware deep links, input handling, and an explicit no-AI disclaimer.
- `static/v3_1.css` with a new responsive sign-in experience featuring a cinematic SCI-green 3D stage, orbit accents, clear sign-in form and accessible controls.
- Sign-in scene reuses `static/hero3d.js`, including the same authentic volumetric SCI logo geometry and shader-based particle-to-mesh animation (5-second sign-in timeline).
- `MIGRATE_V3_DATA.bat` + `scripts/import_previous_data.py` for explicitly importing populated V3 SQLite data and uploaded evidence into a new V3.1 folder with backup.
- Sign-in-specific graphics engine mock and FAQ documentation/QA.

## Modified

- `static/app.js`: sign-in markup; calls bot initialization after every SPA render.
- `static/hero3d.js`: recognizes `data-genesis-context="signin"`, and uses independent intro rules and shorter timeline without changing homepage animation.
- `static/index.html`: includes two additional stylesheets and FAQ script.
- `README.md`, `VERSION.txt`, `START_SCI_CONNECT.bat` release identifiers and usage instructions.

## Intentionally unchanged

- `app/main.py`, `app/db.py`, `migrations/0001_initial.sql`, activity permissions, review logic, V3 public/portal/admin route hierarchy, official CSV and Excel formats, existing demo data schema, and Windows app architecture.

## Known limits

- Rules-based FAQ rather than live generative AI; administrator-specific university support policies are not invented.
- Real Windows WebGL sign-in visual test still required; automated browser rendering only verified the fallback and page structure.
