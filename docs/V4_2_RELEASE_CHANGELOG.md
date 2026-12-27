# SCI Connect V4.2 — Consolidated Release Changelog

## New functional layers

- **V3.7**: password and session controls, protected preferences, local verified backup/restore and integration status (SSO, email, external calendar reported unconnected).
- **V3.8**: selectable real lecturer endorsement for student proposals, controlled final-approval gating, amendment request decisions, line-item budget estimate/approval/actual amounts.
- **V3.9**: independently reviewed SCI venue/equipment requests, conflict checks, searchable resources and per-event task management.
- **V4.0**: verified volunteer duration and leadership history, personalized Achievement Passport and clearly unofficial PDF portfolio.
- **V4.1**: explainable source-linked proposal and budget readiness, protected administrative insights and curated FAQ keyword search.
- **V4.2**: optional installable PWA shell, safe network-only private API policy, per-user reminder/motion/language preferences, `.ics` event calendar downloads.

## Preserved

- V3.6.1 SCI Glass design, logo mesh and particle genesis, sign-in, six emotional mascot assets and existing bot presence.
- Existing public activities, 3ZERO, student/lecturer proposals, administrator approval and audit workflows, attendance, registration, content studio, and official USR/KTP/3ZERO export formats.
- SQLite activity/proposal semantics and non-destructive initial schema compatibility.

## Source changes

- Added: `app/campus_models.py`, `app/campus_api.py`, `static/campus-ui.js`, `static/campus.css`, `static/manifest.webmanifest`, `static/sw.js`, `static/offline.html`, `tests/test_campus_v42.py`, `tests/campus_routes_smoke.cjs`, `tests/campus_offline_layout.py`, `scripts/backup_campus.py`, `scripts/migrate_v36_data.py`, corresponding `.bat` helpers.
- Updated: application/router startup, optional endorsement approval gate, automated reminder preference, navigation and SCI Bot FAQ, launcher labels, docs.
- No remote AI key or new external provider credentials required.

## Versioning policy

The package is an **integrated V4.2** release; versions V3.7–V4.1 are feature milestones within the same source tree, not six separately installable ZIPs. Keep older working V3.6.1 folder until the V4.2 migration and acceptance checks have been completed.
