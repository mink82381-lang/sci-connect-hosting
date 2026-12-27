# SCI Connect V3.6 — Implementation & QA Handoff

**Release:** Combined V3.3 + V3.4 + V3.5 + V3.6 Windows local-review build.  
**Basis:** Previously working V3.2 FastAPI/SQLite/JavaScript/WebGL application.  
**Claim boundary:** This is not an AIU-approved production service.

## Scope built and original features preserved

The project retains the original student/lecturer proposal lifecycle, admin-only approvals, post-event verification, 3ZERO/club records, SCI Bot, real SCl volumetric logo renderer, and original CSV/XLSX reporting contracts. New additive modules implement event calendar/venue warnings, templates/readiness, registration/QR/attendance, feedback/PDF, content/media editing and verified intelligence. An optional demo-event creator is separate from regular startup. Documentation distinguishes planned from actual figures and uploaded media from authentic SCI record images.

## Actual tests executed

| Test | Result | What it demonstrates |
|---|---|---|
| `python -m pytest tests/test_smoke.py tests/test_v32.py tests/test_ecosystem.py -q` | **14 passed** | 10 original backend integration/regression checks + four new ecosystem tests. Covers approval status flow, export heading preservation, role checks, calendar and venue conflict, templates, registration, signed QR, check-in, feedback, participation PDF conditions, content draft/publish, media permissions and staff analytics. |
| `node tests/genesis_engine_smoke.cjs` | **Passed** | Instrumented/mocked GPU buffers, points drawing, skip/pause, cleanup; not a real GPU browser proof. |
| `node tests/genesis_signin_smoke.cjs` | **Passed** | Instrumented sign-in geometry and intro controls; no Windows GPU visual confirmation. |
| `node tests/ui_render_smoke.cjs` | **36 route outputs passed** | All previous V3.2/V3.1 public/student/admin page-template render outputs can be produced. |
| `SCI_TEST_URL=http://127.0.0.1:8767 node tests/ecosystem_routes_smoke.cjs` | **11 new route outputs passed** | New public calendar views, staff calendar, tickets, engagement, content, media, templates and intelligence HTML generated for expected roles. |
| `python tests/ecosystem_offline_preview.py` | **12 layout checks passed** | Six representative routes at 1440 px desktop and 390 px mobile: no horizontal overflow or isolated JS page errors. Captured PNG screenshots in `docs/previews-v36`. |
| `python -m scripts.seed_ecosystem_demo` | **Passed twice** | On a local demo database, created one clearly labeled synthetic approved event and template; subsequent call detected the same example and did not duplicate it. |
| `python -m scripts.import_v32_data ...` | **Dry run passed** | Original V3.2 database read successfully, basic table counts and SQLite integrity verified, no files modified. |
| V3.6 preview schema-column repair | **Passed on a local intermediate DB** | Non-destructively added missing `event_engagement.registered_count`, preserving records, and reconciled active registrations. |

**Screenshots:** `docs/previews-v36/calendar_desktop.png`, `calendar_mobile.png`, `calendar_week_desktop.png`, `intelligence_desktop.png`, `intelligence_mobile.png`, `engagement_desktop.png`, `content_studio_desktop.png`, `tickets_desktop.png` (and corresponding mobiles). These are **offline style/layout captures** using actual generated route HTML and bundled CSS; they are not an assertion that a headless browser successfully navigated a live server or rendered GPU animation.

## Verification that remains open

- **Real browser GUI interactions:** navigation with local Chromium was restricted by the environment (`ERR_BLOCKED_BY_ADMINISTRATOR`). Automated HTML/layout checks do not substitute for clicking and submitting forms through a live Windows browser. Test all form controls manually and with future end-to-end automation where permitted.
- **WebGL animation:** neither live 3D GPU appearance, particle/mesh registration, nor reliable frame rate was visually established. Actual Windows Edge/Chrome GPU testing is required.
- **QR camera:** automated tests validated signed QR SVG and manual token check-in; actual mobile/desktop webcam `BarcodeDetector`, camera permission, lighting and physical scanning were not tested.
- **Same-origin visual CMS preview:** backend draft/publish and editor static layout were tested; iframe highlight, click selection and crop-position slider interactions still require real-browser validation.
- **Scale/concurrency:** atomic seat allocation/unique tickets are implemented but large-load registration stress testing and distributed deployments were not run. SQLite and localhost setup are appropriate for small local evaluation only.
- **Production security and policies:** No real AIU SSO, staff assignment directory, SMTP, dedicated malware scanner, approved university certificate signature, legal retention, consent policy or university-managed live deployment infrastructure. These require institutional review.
- **Reminders:** Automatic in-app sweep scheduled hourly while server is running; no email guarantee or out-of-process background scheduler. Time-driven behavior over weeks was not measured in real use.

## Data/provenance checks

- Legacy V3.1 USR/KTP export still uses original 18 fields; 3ZERO club sheet still nine fields; V3.2 2026 workbook-compatible export maintains original 18 headings including its 3ZERO field; historical 2025 twelve-column source format remains selectable.
- Proposal approval creates an upcoming event but **not** completed verified totals. Post-event report and SCI staff verification are separate transactions.
- Participant registration/check-in does **not** automatically generate verified beneficiary or financial totals. Content editor media remains private until published.
- Existing V3.2 database schema and information are kept unchanged; new tables are additive. A new optional migration helper preserves prior source and saves destination backup before any source-data import.
- The sample SCI Digital Skills Showcase is marked `[DEMO]`, has no verified impact and is available only through explicit opt-in seed in demo mode.

## Essential Windows acceptance checklist before institutional deployment

1. Launch from a new extracted folder with Python 3.11+, log in as student and admin, verify navigation works on current Edge/Chrome.
2. Confirm homepage/sign-in rebuild the authentic SCI 3D logo from particles on each hard refresh and gracefully fall back in reduced-motion or disabled-WebGL modes.
3. Submit a student and a lecturer proposal, save draft, upload documents, request revision, resubmit and approve once; verify events have unique proposal links.
4. Compare calendar month/week/agenda with created approved events and inspect a real venue collision warning.
5. Enable published event registration, issue ticket to attendee, scan/copy code into staff check-in, verify duplicate check-in is idempotent and unauthorized attempts are rejected.
6. After staff marks the event actually completed, test participant feedback and optional local-only PDF participation acknowledgements.
7. Edit a homepage text field in Content Studio, save draft, confirm no public change; publish and confirm update; upload/publish/reposition an actual approved SCI photo.
8. Confirm dashboard numbers track source records and verified-only actual impact; download original Excel/CSV formats and compare headers and rows.
9. Check keyboard navigation, mobile text/control sizing, bot overlap, high-contrast mode and reduced motion; test at 320–1920 px.
10. Configure backups of `data/sci_connect.sqlite3`, `data/.ticket-signing-key`, `uploads/` and audit logs before live usage.

## Known technical warnings

FastAPI currently reports `on_event` deprecation warnings for the optional local hourly in-app reminder sweep. These are **warnings**, not failing tests. The event handlers should be migrated to a supported lifespan implementation during production hardening. Do not expose the localhost server directly to the public internet without an institutional security and scalability audit.
