# SCI Connect Windows V3.2 — QA report

**Tested:** 22 November 2026. **Purpose:** local review build, not university production certification.

## Verified checks

| Check | Result | Evidence / limit |
|---|---|---|
| V3.1 backend regression tests | Passed | 6 inherited tests, unchanged existing activity/club/auth/export operations |
| New V3.2 backend tests | Passed | 4 new tests, including actual student draft → revisions → resubmission → admin approval → report → verification, lecturer account and own data, document access and wrong-role denial, exact exports, no future event completion and numeric budget validation |
| Combined Python suite | **10 passed** | `python -m pytest tests/test_smoke.py tests/test_v32.py -q` |
| Existing UI rendering | **36 route templates passed** | `SCI_TEST_URL=http://127.0.0.1:8766 node tests/ui_render_smoke.cjs` |
| New proposal UI rendering | **14 new route templates passed** | `node tests/v32_ui_render_smoke.cjs`; public upcoming detail also implemented |
| GPU code lifecycle simulations | **2 suites passed** | `node tests/genesis_engine_smoke.cjs`, `node tests/genesis_signin_smoke.cjs`: buffer calls, simulated particles, Skip, Pause, cleanup, fresh-intro mounting |
| Official source headings | **Literal match** | Compared actual workbook row 2 via openpyxl: 2026 18/18, 2025 12/12 |
| Actual 2026 workbook staging | **Passed** | Submitted provided XLSX through authorized protected endpoint in **temporary test database**. 69 non-empty rows staged, 50 rows with review warnings, including month divider and ambiguous/unclassified data. **Not committed/published**. |
| Exact official export contracts | Passed | XLSX valid ZIP package, CSV BOM/headings; 2025, 2026, V3.1 USR/KTP and 3ZERO columns asserted by tests |
| Offline fallback desktop/mobile layout | Passed | Chromium static HTML/CSS captures at 1440 and 390 px, no horizontal overflow and zero page JavaScript errors during snapshot; previews in `docs/previews-v32/` |
| Data migration helper dry run | Passed | Verified intact V3.1/V3.2 SQLite, counts: users 5, activities 10, clubs 6, memberships 2, workflow 27; **no changes made** |

## Not fully verified and must be checked on Windows

- **WebGL particle graphics were not visually rendered in the test browser.** The available Chromium environment blocked/disabled the full GPU graphics context, so the visual screenshots contain the branded 2D fallback. No claim of hardware FPS or perfectly aligned particle-to-solid geometry is made here.
- Live end-to-end UI clicking inside a network-connected Chromium instance was blocked by the environment; browser route content was HTML-rendered offline and server functionality was independently tested through API calls. Verify multi-step form clicks, uploads and actual interaction in your installed Windows Edge/Chrome.
- Real Windows batch/PowerShell launcher was inspected as source but could **not be executed on Windows OS** in this Linux environment. Check Python interpreter PATH, firewall, local port 8000, first-install packages and Windows Defender behavior on device.
- This is not a full independent penetration test, malware-scan deployment, SSO integration, high-concurrency load test, official institutional sign-off or cross-browser certification.
- Institutional approval hierarchy, whether lecturer endorsement is mandatory, timetable conflict policy, official new template and notification email behavior require SCI staff authorization.
- The Excel import feature archives historical source rows and warnings; it **does not automatically reconcile or publish those rows as verified completed activities**, by design.

## Manual review checklist on Windows

1. Extract V3.2 separately, run `START_SCI_CONNECT.bat`, sign in with clearly labeled demonstration users.
2. Reload homepage and sign-in **twice** with Ctrl+R / F5; verify a fresh particle-to-extruded-emblem animation each time, **without Replay button**. Skip/Pause remain functional. Test reduced motion and GPU-disabled fallback.
3. Log in as student. Create draft, navigate away and back, verify autosaved fields and itemized budget, upload a small PDF, submit; observe dashboard and audit timeline.
4. Log in as admin. Open proposal inbox, request changes with explanation; log back in as student, edit and resubmit; admin approves with final USR/KTP classification.
5. Verify the approved event appears in the private event list and public upcoming list only if published, **not** in verified beneficiary totals.
6. After an event that actually occurred, submit evidence and confirm completion; admin verifies. Check converted legacy Activity and matching official report preview/export.
7. Switch the export selector among the 2025, 2026, V3.1 and 3ZERO templates; open saved CSV and XLSX in Microsoft Excel and inspect row count, filters and original headers.
8. Test SCI Bot public/portal/admin answers and expression changes, minimization/keyboard access, responsiveness and absence of blocking overlays.
9. If migrating a populated V3.1 release, stop both servers and run the optional backed-up import procedure, then check original account/activity counts and uploaded files. Do not overwrite an already-populated V3.2 database without reconciliation.

**Verdict:** Functional **local demonstration build suitable for review and further acceptance testing**. Not a formally production-cleared university information system.
