# SCI Connect — Test Plan & Actual Verification

## Automated integration tests

Run `python -m pytest -q tests/`. Verified in the authoring environment on **2026-11-22**: **6 passed** (including sub-assertions across main workflows). The test suite boots a fresh temporary SQLite database and initializes the demo users without modifying the packaged demo database.

| Test | Verification | Result |
|---|---|---|
| Public privacy | Only published approved activities; pending/private direct URLs hidden | PASS |
| Authentication/RBAC/CSRF | Anonymous denied private data; student forbidden exports, other student's records and admin mutation; CSRF missing rejected | PASS |
| End-to-end activity lifecycle | Student draft, submit, admin changes, notification, student edit/resubmit, admin approve, public publication | PASS |
| Official USR/KTP reports | Preview exactly 18 headings; CSV header/row count; XLSX header, frozen top row and row count | PASS |
| 3ZERO & upcoming conversion | Authorized Key Person club lookup; outsider denied; planned item converts to draft; double conversion returns 409; official 9-column preview and XLSX | PASS |
| Dynamic form fields | Admin adds required field, missing value blocks submission, new value passes, disabling preserves historical answer | PASS |
| Private files & club logos | Owner and admin can download private evidence; unrelated and anonymous denied; public club logo API serves uploaded image | PASS |

## Browser testing limitation

An attempt to launch Chromium via Playwright resulted in `net::ERR_BLOCKED_BY_ADMINISTRATOR` even for local `127.0.0.1`, `localhost`, `file://` and `data:` pages. **No actual browser screenshots or visual pass are claimed.** Rendering, form overlap and keyboard behavior must be manually checked in a normal local Chrome/Edge browser after extraction. The JS source passed `node --check`; the Python source passed `compileall`. A separate DOM-free route-render test (`node tests/ui_render_smoke.cjs`) passed for 7 public pages, 9 student pages and 20 admin pages against the local API, but this does not replace visual browser testing.

## Required manual acceptance checklist (Windows 11)

1. Open site at 1440px, 1024px, 768px and 375px. Check header, sidebar, student form and export preview table. Confirm no horizontal page overflow; allow local horizontal scroll within tables.
2. Log in as `student@sci.demo`; create a research activity; save incomplete draft; edit, attach sample PDF, submit and confirm pending status.
3. Log in as reviewer/admin in another browser profile; request changes; review comment appears in student's notification; edit and resubmit; approve and verify public visibility only when publication is checked.
4. Log in as `officer@sci.demo`; select 3ZERO Club Activity and ProgramMatrix; verify Club ID, cluster and advisor are read-only and populated. `student@sci.demo` must be rejected if they try to submit ProgramMatrix records by direct API.
5. Admin creates a new 3ZERO club, adds an existing user as Key Person, creates upcoming, converts once and checks linked draft; second conversion should fail.
6. Admin adds a required dynamic field and dropdown choice; test validation; disable field and verify old activity data remains on record. Try historic records after new required field to confirm no retroactive invalidation.
7. Admin filters USR/KTP and 3ZERO official reports. Download both CSV and XLSX, open in Excel, confirm 18 / 9 exact column names, numeric RM values and source records.
8. Check admin and student routes by directly typing private URLs while signed out or as a student without permission. All unauthorized API reads/writes must be denied.
9. On mobile, test menu/drawer, text labels, status chips, review details and all form sections. Test Escape/Tab/Enter and screen reader reading order where possible.
10. Stop and reopen the Windows application; verify changes persist in SQLite; back up the database with `python -m scripts.backup_db` after installing dependencies.

## Suggested before live deployment

Production load test, external vulnerability scan, consent/retention review for student records, XSS and upload fuzzing, WCAG 2.2 AA assessment, full browser e2e test with Playwright, migration to managed PostgreSQL and file storage.
