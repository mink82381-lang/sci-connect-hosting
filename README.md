# SCI Connect V4.4

Event proposals, SCI approval, registration with QR check-in, verified reports and 3ZERO club records in one local web app.

**School of Computing & Informatics (SCI), Albukhary International University (AIU)**  
**Integrated local Windows release incorporating V3.7 through V4.4**  
**Technology:** FastAPI, SQLAlchemy, SQLite, vanilla JavaScript, custom WebGL SCI emblem, locally bundled SCI Bot images.  
**Deployment status:** Working **local review application**, not university-wide production deployment.

SCI Connect is a proposal-first platform: **student or lecturer proposal → SCI review and approval → preparation/resources → public registration → event check-in → post-event verification → official report**. The system retains the user-approved SCI Glass green/mint visual identity, 3D particle logo entrance on a full refresh, six SCI Bot emotions, V3.6 Event Calendar, Registration/QR, Content Studio, and verified export contracts.

## New in V4.4

- **Restore and data import** close the database before replacing it, and put uploaded files back if the swap fails.
- **Charts, layout and offline support** work under the strict content security policy.
- **Nobody can review their own activity** on the older activity route.
- **Demo mode** can be switched off in System Settings. Turn it off for real events: it allows QR check-in at any time.
- **Adviser endorsement:** lecturers can read what they endorse, asking for changes returns the proposal to the student, and a resubmitted proposal needs endorsing again.
- **Events:** cancelling frees rooms and notifies registrants; approved date changes move bookings and ask SCI to confirm them again; past events leave the Upcoming list.
- **Students** can cancel a registration, and log volunteer hours after being checked in.

## Start on Windows 11

1. Download or clone this project into a **new** folder (not over an existing SCI Connect folder).
2. Ensure **Python 3.11+** is installed. The launcher uses `py -3` if available and creates a `.venv` within this project.
3. Double-click `START_SCI_CONNECT.bat`. The first run uses internet to install the Python requirements, including `tzdata` for Malaysia on Windows.
4. Visit **http://127.0.0.1:8000** in Microsoft Edge or Chrome. Leave the launcher terminal running while using the app.
5. The first start creates a demonstration database with the **demo accounts below**. The package is designed for a single local machine, not as an authenticated remote university server.

| Local demo role | Email | Password |
|---|---|---|
| SCI admin | `admin@sci.demo` | `SCI-Connect-Demo-2026!` |
| SCI reviewer | `reviewer@sci.demo` | Same |
| Student | `student@sci.demo` | Same |
| Club officer | `officer@sci.demo` | Same |
| Club member | `member@sci.demo` | Same, unless separately changed |

These are **fictional DEMO accounts**. Do not deploy this demo database on a public network. For a student test, start with the Student account. Sign in as Admin to create a lecturer account in **Users & Roles** and optionally enable an adviser endorsement rule in **Security & Integrations** only after SCI confirms its actual policy.

## Included version milestones

| Version | Working features in this release | External dependencies/limitations |
|---|---|---|
| **V3.7 Secure & Connected** | Session inventory/revoke other sessions, authenticated password change, private user preferences, verified local SQLite+attachment backup/restore, integration status. | University SSO and SMTP are **not connected**; official account recovery and production deployment require institution approval. |
| **V3.8 Advanced Approval & Finance** | Optional lecturer endorsement before student-proposal approval, append-only endorsement decisions, approved-event amendment requests, reviewed amendment history, separate estimated/approved/actual budget items. | Endorsement is **off by default**; no external finance payment/accounting integration. |
| **V3.9 Event Operations Hub** | Admin-configured venues/equipment, explicit booking requests and decision outcomes, overlapping approved reservation conflict checks, event task board, proposed volunteer hours. | Venue requests are **not actual campus reservations** until authorized SCI admin confirms them; offline QR scanning not implemented. |
| **V4.0 Achievement Passport** | Personal verified event check-ins, independently verified volunteer minutes, admin-confirmed leadership, private printable participation PDF. | Portfolio clearly marked unofficial; not an academic transcript or automatically accredited participation certificate. |
| **V4.1 SCI Intelligence Pro** | Transparent rule-based proposal readiness, budget inconsistency warnings, endorsement status guidance, protected source-linked operational analytics, curated FAQ keyword search. | Not a generative LLM; no autonomous approval, no external predictive model. |
| **V4.3 SCI Everywhere** | Installable PWA manifest, safe offline notice/static assets, private API network-only policy, personal reminder/reduced-motion preferences, event `.ics` calendar download. | No background synchronization, offline attendance, push delivery, or completed Bahasa Melayu UI translation; language preference groundwork only. |

## New UI navigation

**Student / lecturer:** `Event Operations`, `Achievement Passport`, `Proposal Guidance`, `Account & Preferences`, and for lecturer accounts `Adviser Endorsements`. Inside Event Operations, each proposal has `Budget & approvals`; each approved event has an `Event Task Board` and volunteer-hour submission.

**SCI admin:** `Venues & Resources`, `Budget Reviews`, `Event Amendments`, `Volunteer Verification`, `Explainable Insights`, and `Security & Integrations` alongside all previous V3.6 routes. Approval, document review, event registration, 3ZERO content, reports and exports remain accessible.

**SCI Bot:** Updated local FAQ for budgets, venue requests, adviser endorsements, approved amendments, passport, installations and account settings. The bot does not view passwords or approve requests, and does not fetch an external AI model.

**Visual continuity:** Existing particle-to-volumetric-3D SCI logo and login effects are preserved. The animation auto-plays on a fresh full page refresh; the Replay button remains removed. New pages have subtle entrance motion, crisp light operational surfaces and dark forest identity panels. Users may reduce motion.

## Test a complete university event workflow

1. Sign in as student. Go to `Propose an Event`; complete proposal details, budget estimates, venue, objectives and supporting documents, and submit.
2. Before submission, open `Event Operations > Budget & approvals` for an itemized budget and, if policy requires, select a real assigned lecturer account for endorsement.
3. Sign in as admin. Review the proposal and either request revision, reject with reasons, or approve. If endorsement policy is enabled, student proposals must have a lecturer endorsement before final approval.
4. Student uses Event Operations to request a venue/equipment item. Admin confirms resources separately. Approved-event Task Boards organize preparation.
5. Admin may publish an approved upcoming event and enable registration. A signed-in participant registers and gets a private QR ticket; staff records actual check-in.
6. After the event, its organizer files actual outcomes and evidence. Admin independently verifies the post-event report. Only verified records join the new completed-event reporting dataset; legacy approved activities retain their established contract.
7. Authorized participants can see staff-confirmed attendance in their Achievement Passport and report volunteer hours; an admin verifies them only once the event's post-event report is verified.
8. Admin uses `SCI Intelligence` / `Explainable Insights` / `Official Exports` to review source-backed measures. The 2025, 2026 and legacy V3.1 source heading formats remain separate and versioned.

## **Important: migrate your real V3.6.1 work safely**

If you have been creating actual records in an earlier V3.6.1 copy, **do not** copy this demo package over its folder. Stop both servers. Run `MIGRATE_V3_6_DATA.bat` inside the new V4.4 folder and point it at your **existing SCI Connect folder (V3.6.1 to V4.3)**.

- First stage is a **dry run**, displaying source and destination record counts.
- Confirmed stage backs up the V4.3 destination and **replaces** its SQLite database with a transaction-consistent copy from V3.6.1. It is **not a merge**.
- Uploaded files and the QR ticket signing key are also copied when present. Old source remains unchanged.
- On next V4.3 startup, new V4.3 tables are added without deleting existing rows.
- If V4.3 already contains new records, **do not import** without first deciding which dataset to keep. The helper does not reconcile two modified databases.

To protect data, stop the app and double-click `BACKUP_SCI_CONNECT.bat`. It creates a local `backups/` folder with a verified SQLite backup, uploads and SHA-256 manifest. `RESTORE_SCI_CONNECT.bat` checks the manifest, performs a dry run and requires the exact `RESTORE` confirmation.

**Treat backups as private**: they contain hashed account secrets, private student/lecturer records, uploaded documents, and may contain QR signing keys. Do not post or share backup archives online.

## Security and infrastructure boundaries

- Local service binds to `127.0.0.1:8000` only. For real SCI-wide access, obtain a reviewed hosted architecture, HTTPS, secure proxy/storage, automated protected backups, roles, institutional SSO integration, and formal privacy approval before allowing students to use real accounts.
- The existing HTTP-only session cookie, same-origin/CSRF checks, server-side owner and administrator rules, upload restrictions and audit events remain. This is not a substitute for a penetration test.
- The installer does **not** send email, enroll external accounts, register real university rooms, or run cloud jobs. In-app reminders work only when the local server remains running, and honor the new opt-out setting for automated reminders.
- QR camera scanning remains browser/hardware dependent. GPU particle effects cannot be guaranteed on devices without usable WebGL; a static SCI logo fallback is provided.
- Although English/Bahasa Melayu language preference is stored, most screens remain English-first. Do not describe translations as officially approved.

## Technical documentation and QA

- `docs/V4_2_TECHNICAL_ARCHITECTURE.md` — endpoints, data structures, roles, migration strategy.
- `docs/V4_2_WORKFLOWS.md` — core user journeys, approval and resource decision semantics.
- `docs/V4_2_DATA_SAFETY.md` — backup, import, signing keys and restoration.
- `docs/V4_2_DESIGN_MOTION.md` — visual/animation system and accessibility.
- `docs/V4_2_QA_REPORT.md` — actual test evidence, pass/fail, limitations.
- `docs/previews-v42/` — desktop/mobile **static-layout** captures (not actual WebGL or full clicked browser sessions).

After installing the dependencies, from the project root, run:

```bat
.venv\Scripts\python.exe -m pytest -q tests
```

The app source is intended to be maintainable. New V4.3 backend modules are `app/campus_models.py` and `app/campus_api.py`; UI is `static/campus-ui.js` + `static/campus.css`, with `static/manifest.webmanifest`, `static/sw.js`, and `static/offline.html` for installability.


[Motion details](docs/V4_3_MOTION_STUDIO.md) · [V4.3 QA results](docs/V4_3_QA_REPORT.md)

## V4.3 Motion Experience

- Original 8-second MP4 loop (`static/assets/motion/sci-signal-loop.mp4`): flowing data signals, circuit traces, a 3D-style grid and mint/forest nodes. This footage was generated specifically for SCI Connect, not taken from stock sites. No audio, external streaming or API dependency.
- The video plays muted, automatically and on loop when available, behind a readability overlay. It pauses when scrolled out of view or when the tab is hidden, with a visible **Pause background** control. The setting persists on this browser.
- On small/mobile screens, `prefers-reduced-motion`, and Data Saver, the branded image poster is shown instead of playing video; the form, navigation and 3D fallback remain usable.
- Motion effects: scroll entrances on editorial sections, perspective-informed hover light on public cards, an SCI typography ribbon, and brief workspace heading transitions. None are required to navigate or submit forms.
- Exact generator script: `scripts/generate_motion_background.py` (for development only; end users do not need Python graphics packages or ffmpeg, which were used to render the MP4).
- To disable video permanently on a browser, use **Pause background** on the homepage or sign-in. Re-enable with **Play background**; separate **Pause motion** remains the existing 3D logo control.

