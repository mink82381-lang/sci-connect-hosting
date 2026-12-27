# SCI Connect V3 — source change log

## New

- `static/v3.css`: page-wide design layer for the entire SCI application, including public, student/admin workspaces, forms, tables, reports, dialogs and responsive behaviors.
- `tests/genesis_engine_smoke.cjs`: simulated GL buffer/draw lifecycle and intro control test.
- `docs/PARTICLE_GENESIS_TECHNICAL.md`, `docs/V3_DESIGN_SYSTEM.md`, `docs/V3_QA_REPORT.md`, `docs/V3_CHANGELOG.md`.
- `scripts/import_v2_data.py` and `MIGRATE_V2_DATA.bat`: optional explicit/backup-safe import from the user's real V2 folder.

## Changed

- `static/hero3d.js`: V2 exact authored solid mesh retained; new area-weighted triangle surface sampling, 3D point cloud shader and time-driven particles-to-solid materialization. Skip, replay, pause, reduced motion and diagnostic API. No external runtime 3D library.
- `static/app.js`: V3 hero markup, controls, stronger institutional messaging, actual approved-activity editorial gallery and keyboard/manual controls; public inner-page headers and archive cards; restyled shared workspace headings, metrics and layout. `SCI3D.unmount()` before SPA route transitions to prevent leftover GPU loops.
- `static/index.html`: V3 CSS and title; optional remote font imports removed for offline runtime.
- `README.md`: V3 setup, architecture, migration, known visual QA limitations and required Windows acceptance.
- `VERSION.txt`: V3 label.

## Deliberately preserved

- `app/main.py`, `app/db.py`, `app/seed.py`, `migrations/`, database contracts, URLs, cookies, CSRF, file security, role permissions, data schema and existing demo records.
- Original `static/assets/sci-logo.png`, extruded OBJ/MTL assets and SCI branding colors.
- `START_SCI_CONNECT.bat` and PowerShell launcher, existing requirements, V2 and V1 static styling as baseline layers.
- Existing USR/KTP column order (18), official 3ZERO columns (9), approved-only reporting rules, role-scoped exports and workflow history.

## Known limitations

- WebGL animation not actually visual-tested on a physical Windows GPU in the sandbox. Real device verification is required.
- The additional reference Pinterest short links were inaccessible; design interprets the user's description and earlier card example rather than claiming exact replication.
- The local V3 ZIP includes the original **demo** database snapshot. Your unique V2 changes cannot be copied from your laptop automatically. Use the optional import helper with your actual V2 folder.
- This is a local demonstration, not a security-audited, SSO-integrated official AIU deployment.
