# Database Schema (V1)

Implementation: SQLAlchemy 2 ORM in `app/db.py`; local SQLite file `data/sci_connect.sqlite3`. Tables initialized via `Base.metadata.create_all`. A SQL snapshot of initial DDL is also in `migrations/0001_initial.sql`. No schema changes run destructively. **Formal managed migrations (Alembic) are a production follow-up.**

| Table | Primary relations and behavior |
|---|---|
| `users` | Unique email, student ID, role (student/reviewer/admin), active flag, scrypt password hash. |
| `login_sessions` | Foreign key to user, one-way SHA-256 session token hash, CSRF secret. |
| `clubs` | Unique name and `club_code`, advisor, cluster, model, logo, active/public flags. |
| `memberships` | `club_id`, `user_id` unique pair, Key Person/Member role, active flag. |
| `activities` | One canonical activity. Owner and optional club foreign keys, data, funds, reporting classification, custom JSON, status, timestamps, version and optional one-to-one upcoming conversion. |
| `attachments` | Private randomized disk objects, activity foreign key, kind, MIME, size and safe display filename. |
| `workflow` | Append-only activity actions, actor, timestamp, reason/comment and optional edit snapshot. |
| `upcoming` | Planned club event. Referenced by optional unique `activities.upcoming_id`; conversion is one-time. |
| `notifications` | Per-user notification, read state, internal deep link, timestamp. |
| `custom_fields` | Schema key/type/required/active/visible/editable/section/options. Historical answer values survive field disabling. |
| `dropdown_options` | Category and stable value unique pair, availability and sort order. |
| `settings` | Key/value branding, academic year, upload limit, publication flag, demo indicator. |
| `audit` | Actor, action, entity, source ID, parameters and timestamp. |

**Foreign keys:** `activity.owner_id → users.id`, `activity.club_id → clubs.id`, `activities.upcoming_id → upcoming.id`, membership pair → users/clubs, file/workflow → activity, notification → user. This enforces a single source of truth for activities reused across public, club, dashboard and export modules. Database writes are transactional via session commits; review uses an optimistic `version` check.

**Analytics counting:** counts by activity include distinct activity rows only; USR/KTP are classification subsets, while 3ZERO counts the independent `is_3zero` flag. Beneficiaries and funding sum approved records in the selected filter, and do not count drafts, pending or rejected submissions. 3ZERO official club export includes each club as one row with semicolon-joined approved activity titles/dates, active member name/ID pairs and planned upcoming titles/dates. The source record IDs remain internal in export preview.

**Export contract:** see wireframes or code's `USR_COLS` (18 verbatim headings) and `CLUB_COLS` (9 verbatim headings). CSV uses UTF-8 with BOM for Excel compatibility. XLSX has a frozen header, filter row, styled headers and number-typed funding columns. Guard against spreadsheet formulas by escaping dangerous leading characters in text cells.
