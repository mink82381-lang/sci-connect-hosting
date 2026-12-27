# SCI Connect V3 — Verification report

**Run date:** 2026-11-22 (Malaysia UTC+8)  
**Scope:** local Windows-runnable development package, not public production deployment.

## Executed tests

| Check | Result | Evidence / qualification |
|---|---|---|
| Backend integration | PASS | `python -m pytest -q tests/test_smoke.py`: 6 passed in isolated temporary SQLite database |
| Template/render routes | PASS | `node tests/ui_render_smoke.cjs` against local app server: 36 pages rendered (7 public, 9 student, 20 admin) |
| GPU engine lifecycle mock | PASS | `node tests/genesis_engine_smoke.cjs`: 18,500 sampled particles loaded into typed point buffers, `gl.POINTS` draw issued, controls and buffer/program cleanup exercised |
| Source syntax | PASS | `node --check static/app.js` and `node --check static/hero3d.js` |
| CSV / XLSX integrity | PASS | Included Python integration suite checks USR 18 exact headings/order, CSV/Excel row counts, XLSX sheet freeze, preview/source IDs; 3ZERO 9 exact headings and authorized download |
| Activity review and roles | PASS | Included Python integration suite checks draft → changes → resubmission → approved; public privacy, CSRF, 3ZERO key-person permissions, private attachments, custom fields |
| Static desktop layout | PASS WITH LIMITATION | Chromium `page.set_content` with rendered public HTML and inline V3 CSS, 1440×900. Screenshot captured; no horizontal overflow or page errors |
| Static mobile layout | PASS WITH LIMITATION | Chromium `page.set_content`, 390×844. Full-page fallback screenshot captured; no horizontal overflow or page errors |
| Actual Chromium localhost browsing | BLOCKED | Chromium returns `net::ERR_BLOCKED_BY_ADMINISTRATOR`, preventing true browser route-navigation and end-to-end interaction QA |
| Real GPU/WebGL drawing | **NOT VERIFIED** | Headless browser returned no usable WebGL context. Screenshots show PNG fallback, not the GPU particle sequence; mock cannot prove visual motion quality |
| Windows Edge/Chrome physical GPU | **NOT VERIFIED** | Cannot remotely run user's Windows hardware; user must perform the manual acceptance sequence below |
| 320/768/1024 breakpoints & keyboard audit | PARTIAL | Responsive rules and keyboard handling exist; actual end-to-end audits on these exact sizes not performed |

## Visual artifacts

- `SCI_Connect_V3_Hero_Preview.png`: HTML/CSS layout with no-WebGL fallback in a static browser document.
- `SCI_Connect_V3_Desktop_Preview.png`: complete public homepage, 1440px static full-page capture.
- `SCI_Connect_V3_Mobile_Preview.png`: public homepage, 390px static full-page capture.
- `SCI_Connect_V3_Activities_Preview.png`: public activities static browser capture.
- `SCI_Connect_V3_Admin_Preview.png`: admin dashboard static authenticated-template browser capture.
- `SCI_Connect_V3_Student_Preview.png`: student dashboard static authenticated-template browser capture.

These previews are **not claimed to show the real particle reconstruction**. They are static checks generated from genuine public API content/rendered templates. They are not independent mockups or video recordings.

## Required Windows acceptance checklist (not yet executed)

1. Extract V3 ZIP in a separate folder and run `START_SCI_CONNECT.bat` on Windows 11; verify site responds at `http://127.0.0.1:8000`.
2. In new Edge/Chrome InPrivate session, observe visibly scattered individual particles, then the exact SCI logo reconstructing and entering its lit rotating 3D state without a spatial jump.
3. Observe rendering during stages; inspect `window.SCI3D.status()` in DevTools (expect `{mode:'webgl',particleCount:...,ready:true,...}`); measure rendering FPS at desktop/mobile GPU under normal conditions.
4. Verify Skip, Replay multiple times, Pause/Resume, pointer drag, and that returning to the homepage does not force replay during same tab session.
5. Disable WebGL; ensure original SCI logo fallback and functional website. Enable reduced motion; ensure intro starts at a static final state.
6. Visit public, student and administrator pages. Verify sign-in, draft/submit, evidence, changes requested, approve, 3ZERO clubs/members, reports and official downloads from a real browser.
7. Review 320/375/768/1024/1440px device widths, keyboard navigation/focus and user-permitted content disclosure.
8. Validate that importing V2 data uses manual confirmation, backups original V3 records and does not modify the V2 folder.

## Production readiness

**NOT PRODUCTION READY.** A university deployment still requires live deployment hardening, SSO/institutional account management, privacy and retention approval, professional security review, offsite backups, managed production storage and complete browser/accessibility/load testing.
