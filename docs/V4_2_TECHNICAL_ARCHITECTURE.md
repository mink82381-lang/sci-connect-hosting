# SCI Connect V3.7–V4.2 — Technical Implementation

## Architecture

The original application remains **FastAPI + SQLAlchemy ORM + SQLite + local bundled JavaScript and CSS**. New endpoints attach via `app.include_router(campus_router)` before the catch-all SPA route, and tables are registered before the initial `Base.metadata.create_all(engine)` call. This leaves existing V3.6.1 users, activities, event proposals, post-event reports, `USR_COLS` and `CLUB_COLS` untouched. SQLite foreign keys stay enabled. All campus record creation and decisions are performed in server transactions and logged using the existing `Audit` records.

**New backend modules:** `app/campus_models.py` and `app/campus_api.py` (authenticated campus routes and data).  
**Updated modules:** `app/proposal_api.py` (optional lecturer endorsement gate before final student approval); `app/ecosystem_api.py` (scheduled reminder preference honor); `app/main.py` (PWA route assets and the new API router).  
**Frontend:** `static/campus-ui.js` handles new routes; `static/campus.css` adds responsive operational styling. Original SCI3D, SCIBot, export, calendar, registration, Content Studio and proposals components remain in service.  
**Windows:** `BACKUP_SCI_CONNECT.bat`, `RESTORE_SCI_CONNECT.bat`, `MIGRATE_V3_6_DATA.bat`, plus existing launchers and requirements with tzdata.

## New data entities

| Entity | Purpose / source of truth | Primary lifecycle |
|---|---|---|
| `campus_preferences` | Per-user language, reminder opt-out, motion preference | Authenticated user writes own settings |
| `campus_endorsements` | Student proposal → named lecturer review, unique per lecturer/proposal | Pending → Endorsed / Changes requested |
| `campus_amendments` | Immutable requested changes + original proposal snapshot, admin decision | Pending → Approved / Rejected |
| `campus_budget_items` | Quantities and exact integer currency cents for estimates, approvals and actuals | Draft editing → separate admin approvals and actuals |
| `campus_venues` | SCI-configured venue directory; not a campus room-booking system | Admin configured, active |
| `campus_resources` | SCI-configured equipment inventory | Admin configured, active |
| `campus_resource_requests` | Proposed venue/equipment + time window; administrative confirmation | Pending → Approved / Rejected |
| `campus_tasks` | Task board per approved event, optional assignment to organizer/admin | Todo → In progress → Done |
| `campus_volunteer_hours` | Claimed minutes, verifier and timestamp | Pending → Verified / Rejected |
| `campus_leadership` | Admin-confirmed leadership roles and club associations | Verified record, no automatic awards |
| `campus_integrations` | Reserved integration status to show lack of external connections honestly | Not connected by default |

Previous tables (`event_proposals`, `approved_events`, `post_event_reports`, `event_registrations`, `event_feedback`, `content_blocks`, and official export runs) remain canonical. A proposal's `status='approved'` does not imply a completed event or verified post-event outcomes. Do not derive academic hours or awards from event attendance unless separately verified.

## HTTP APIs — added in V4.2

All endpoints below live under `/api/campus`. Routes not marked public use `actor` (validated local session and CSRF for writes). The existing V3.1 `admin` and `reviewer` roles remain distinct.

| Method + path | Caller | Function |
|---|---|---|
| `GET /health` | Any | Local health/version indicator; no sensitive values |
| `GET, PUT /preferences` | Signed-in owner | Language/reminder/motion settings |
| `GET /security/sessions` | Signed-in owner | Created timestamps for own sessions, current marker |
| `POST /security/signout-other-sessions` | Signed-in owner | Revoke other logins |
| `POST /security/password` | Signed-in owner | Verify current secret, require strong replacement, revoke others |
| `GET /admin/integrations` | Admin | Explicit SSO/email/calendar integration status (`not_connected`) |
| `GET, PUT /admin/workflow-policy` | Admin | Optional student lecturer-endorsement rule, initially disabled |
| `GET /lecturers` | Signed-in | Active SCI lecturer name/ID list for endorsement picker |
| `GET, POST /proposals/{id}/endorsements` | Proposer/admin (write), authorized viewer | Request an assigned lecturer endorsement and inspect decisions |
| `GET /endorsements/mine` | Lecturer/admin | Assigned endorsements |
| `POST /endorsements/{id}/decision` | Assigned lecturer only | Endorse or request corrections |
| `GET, POST /proposals/{id}/amendments` | Proposer/admin (read), proposer write | Immutable approved-event change requests |
| `GET /admin/amendments` | Reviewer/admin | Queued pending and past amendments |
| `POST /admin/amendments/{id}/decision` | Admin | Reapprove/reject controlled changes; preserve version history |
| `GET, POST /proposals/{id}/budget` | Owner/staff (read), authorized editor write | Itemized finance lines and reconciled totals |
| `PATCH /budget/{id}` | Authorized editor, admin for actual/approved | RM cents edits, separate estimate/approved/actual |
| `GET /resources` | Signed-in | Active venues/equipment directory |
| `POST /admin/venues`, `/admin/equipment` | Admin | Add resource entries |
| `GET, POST /requests` | Authorized signed-in | View own/staff request list; submit one request |
| `POST /admin/requests/{id}/decision` | Admin | Confirm/decline, check overlaps and quantity limits |
| `GET, POST /events/{id}/tasks` | Event owner/admin/reviewer where permitted | Event task board and task creation |
| `PATCH /tasks/{id}` | Owner/assignee/admin | Move task status |
| `GET /passport` | Signed-in owner | Verified participation / volunteer / leadership records |
| `GET /passport.pdf` | Signed-in owner | Private unofficial source-backed PDF |
| `POST /events/{id}/volunteer-hours` | Event organizer | Submit claimed minutes (not yet verified) |
| `GET /admin/volunteer-hours` | Reviewer/admin | Volunteer review queue |
| `POST /admin/volunteer-hours/{id}/verify` | Admin | Requires verified post-event report; prevents self-verification |
| `POST /admin/leadership` | Admin | Record independently confirmed student/lecturer leadership |
| `GET /insights/{id}` | Proposer/staff | Explainable proposal completeness, venue and budget differences |
| `GET /knowledge/search?q=...` | Signed-in | Ranked published curated FAQs, audience-filtered, with source article IDs |
| `GET /analytics` | Reviewer/admin | Counts with explicit table names and verified-only measure distinction |
| `GET /events/{id}/calendar.ics` | Authorized user | Download MYT calendar invite for approved noncancelled event |

## Approval and integrity constraints

- Existing `proposal_decision` accepts a student proposal only after at least one `endorsed` record when `require_adviser_endorsement=true` and the decision is `approved`. Default remains `false`, preserving past behavior. This is not a claim of actual SCI policy.
- Other status transitions are still controlled by the existing V3.2 workflow. Amendments to approved events are separate approved/rejected records and cannot silently edit the previously submitted proposal. Version history preserves the change.
- The proposed venue/equipment record is **pending**, not booked, until an admin approves. An approved resource cannot overlap another approved booking of the same venue; equipment inventory cannot be over-allocated for overlapping periods. Venue availability only reflects records in this local system, not external university scheduling.
- Budget values use integer MYR cents to avoid float accumulation within new budget lines. Historical proposal `estimated_external_fund`/`estimated_own_fund` remain distinct original ORM floats for backward compatibility.
- Participation Passport displays only staff-checked registrations, admin-verified volunteer hours and admin-confirmed leadership, not total registrations or self-reported hours.
- Auth checks are server-side. There are no unauthenticated proposal/attachment/password inspection endpoints. `knowledge/search` reads only published curated content relevant to a user's role.
- Personal account settings don't change university permissions; changing password invalidates other local sessions and requires the current password.

## External integration interfaces — not active

The application does **not** have university OIDC metadata/client credentials, mail-service configuration, official room scheduling endpoints, transcript registry access or an approved external AI provider. The UI shows these connections as unavailable and does not attempt to simulate messages or SSO responses. For production, obtain these secrets and agreements with institutional IT and implement/validate a separate secure adapter; never place access keys in browser JavaScript.

## PWA and mobile

`/manifest.webmanifest`, `/sw.js` and `/offline.html` are served from the FastAPI root. The SW precaches public identity/appearance assets and a static offline message; protected API data and generated QR codes are network-only. Navigations are network-first with an offline notice rather than locally cached protected screens. Manual ICS export requires an authenticated owner or publicly published event. Language preference is stored, but full Malay content is **not** claimed or delivered pending reviewed translations.
