# SCI Connect V4.2 — Quality Assurance & Release Review

**Release:** integrated V3.7–V4.2 local Windows review build  
**Date:** 23 November 2026  
**Starting point:** V3.6.1 timezone-fixed source and its demonstration SQLite database  
**Scope:** additive campus workflow extensions; V3.6.1 backend, official exports, SCI visual identity and existing UX retained

## Actual tests executed

| Check | Actual result | Validation level |
|---|---|---|
| Python API/integration regression: `python -m pytest -q tests/test_smoke.py tests/test_v32.py tests/test_ecosystem.py tests/test_campus_v42.py` | **20 passed**; four inherited FastAPI `on_event` deprecation warnings | In-process real FastAPI + isolated SQLite; role, data and endpoint tests |
| Existing public/student/admin UI route output: `node tests/ui_render_smoke.cjs` | **36 route cases passed** | DOM-free route HTML rendering; not full browser interaction |
| Earlier V3.2 proposal/admin routes: `node tests/v32_ui_render_smoke.cjs` | **14 route cases passed** | DOM-free route HTML rendering |
| Existing V3.6 event/calendar/content routes: `node tests/ecosystem_routes_smoke.cjs` | **11 route cases passed** | DOM-free route HTML rendering |
| Added V4.2 operational/student/admin routes: `node tests/campus_routes_smoke.cjs` | **10 route cases passed** | DOM-free route HTML rendering |
| Logo particle engine `node tests/genesis_engine_smoke.cjs` and login variant `node tests/genesis_signin_smoke.cjs` | **2 engine mock suites passed** | Synthetic GPU API mock only, **not real GPU browser rendering** |
| Offline desktop/mobile layout check: `python tests/campus_offline_layout.py` | **14 screen/viewport checks passed** — 7 routes × 1440px and 390px; no horizontal overflow detected | Chromium `set_content` isolated static rendering; not fully routed browser runtime |
| Local HTTP startup | `GET /api/campus/health` returned `status=ok`, `version=4.2`; manifest route served | Linux localhost dev server; not Windows launcher verification |
| SQLite migration helper | Dry-run and confirmed import from isolated source/destination copies succeeded; source unmodified | File copy, integrity checks, user/event/proposal counts preserved |
| SQLite verified backup helper | Backup with SHA-256 manifest and restore dry-run on isolated files succeeded | Data continuity workflow; do not extrapolate to multi-user hosted DB |
| Official export contracts | Inherited tests pass for legacy 18-column USR/KTP and 9-column 3ZERO; existing 2025/2026 template handlers remain present | Regression contract; not an institution sign-off of official new templates |
| ZIP packaging | Verified via `zipfile.testzip`, required files and database integrity | Python archive test |

## Functional scenarios covered by six newly added tests

1. User-level settings, active session listing/revocation, password-change validation and admin-only integration status.
2. Lecturer endorsement creation and role restrictions, administrator final decision gate when enabled, itemized proposal budgeting and owner access controls.
3. Approved-proposal amendments requiring a separate decision record, without uncontrolled mutation of the original proposal.
4. Venue and equipment request review including overlap warnings; assigned task creation/status transitions and authorization boundaries.
5. Staff-verified attendance/volunteer hours and leadership entries contributing to a private Achievement Passport; PDF export tested.
6. Source-linked proposal readiness/insights, single-event `.ics`, installable PWA metadata, restricted admin endpoints and sensitive API caching rules.

## Security and data protection reviewed

- **Preserved:** the V3.6.1 session, CSRF, local upload validation, owner/admin access checks and existing audit trail; added endpoints implement authorization by server role and object ownership.
- **New:** scoped session-revocation/password-change operations, opt-in adviser rule (disabled by default), staff-reviewed event resources, encrypted-in-transit **not available in local HTTP demo**, private portfolio access, and additive campus tables.
- **Backups:** demo database copied via SQLite backup API; attachment copies and QR signing key preserved when present. Import/restore are **not database merges**; stop both applications and use dry run + explicit confirmation. Backup archives are sensitive and must be kept private.
- **PWA:** caches static/public shell files only, not private proposal, identity, QR, or check-in API responses. Cache policy should be penetration-tested before public deployment.

## Known limitations / not verified

- **Live Windows 11 execution:** Python launcher/batch scripts were inspected, but cannot be executed in this Linux environment. Test the first-run installation (including `tzdata`) in the actual user's Windows environment.
- **Actual WebGL particle assembly:** browser navigation to the local test server was blocked in the available Chromium sandbox, so GPU animation, timing, camera behavior and 60fps cannot be claimed as passed. The WebGL-engine mock tests do not prove physical GPU results.
- **Real camera QR check-in:** the signed ticket/attendance API and SVG rendering have tests, but a Windows/mobile camera walkthrough is required.
- **Campus-wide SSO, SMTP, institutional room reservations, real cloud sync, push delivery:** not connected. Integration status explicitly reports `not_connected`; users should not rely on these for live communications or venue promises.
- **Offline mode:** PWA provides static shell and an honest offline notice; **offline check-in and offline proposal submission are not built**.
- **AI:** intelligence is transparent deterministic rules/keyword retrieval, not a hosted generative model. There is no autonomous event approval.
- **Languages:** English/Bahasa Melayu preference can be stored; full verified Malay translations are not shipped.
- **Formal university approvals:** actual SCI approval hierarchy, authorized staff, legal signatures and official participant qualification policy require institution confirmation. No fake official signatures or academic transcripts are generated.
- **Scalability/security:** SQLite/localhost is suitable for pilot testing, not an audited shared university service. A future deployment requires HTTPS, institutional identity, access review, disaster recovery, backups, concurrency/load tests, privacy/data retention evaluation, and accessibility review with assistive technologies.

## Suggested Windows 11 acceptance checklist

1. Extract ZIP into a fresh separate folder; run `START_SCI_CONNECT.bat` with Python 3.11+ and confirm initial pip installation, Malaysia timezone and local browser load.
2. Sign in using **fictional demo accounts**; create a lecturer with admin account, change demo passwords before any real pilot.
3. Student submits proposal and itemized budget; lecturer endorses if policy enabled; admin independently approves.
4. Admin creates venue/equipment inventory and reviews a booking; overlapping confirmed bookings should produce a warning/rejection.
5. Assigned event team member updates task board; authorized attendance user checks in; staff verifies volunteer hours and leadership.
6. Achievement Passport PDF displays correct private verified entries; unauthorized users are denied.
7. Download original 2025, 2026, legacy USR/KTP and 3ZERO Excel exports and compare header cells and row filters with source.
8. Reload home/sign-in twice to observe WebGL SCI particle reconstruction; verify reduced-motion fallback and mascot controls.
9. Install PWA; disconnect network and verify offline notice rather than cached private page data.
10. Stop server; back up active SQLite/attachments; test restore on a **separate copy**, not the live folder.

**Conclusion:** The V4.2 release passed the available API, regression, offline layout and packaging checks and is suitable for **local review and further acceptance testing**. It is **not verified or authorized for institution-wide production rollout**.
