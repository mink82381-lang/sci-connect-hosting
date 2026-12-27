# SCI Connect — Route Map

Routes rendered by the single client-side UI (`static/app.js`) using distinct public, student and administration layout components. All API access is enforced by the Python backend; the sidebar alone is **not** a security boundary.

## Public (anonymous)

`/` SCI homepage; `/activities` public directory; `/activities/:id` public activity; `/clubs` public club directory; `/clubs/:id` public club profile; `/about`; `/sign-in`.

## Student (authenticated)

`/portal` dashboard; `/portal/activities` own activity list; `/portal/activities/new` create; `/portal/activities/:id` own details and timeline; `/portal/activities/:id/edit` reusable edit; `/portal/clubs` club directory; `/portal/clubs/:id` club detail (membership-dependent); `/portal/my-club` membership and events; `/portal/notifications` notifications; `/portal/profile` account details.

## Reviewer + administrator

`/admin` overview; `/admin/activities` all activities; `/admin/reviews` pending queue; `/admin/activities/:id/review` form and review timeline; `/admin/usr-ktp` classified records; `/admin/clubs` club directory; `/admin/clubs/:id` club details; `/admin/club-activities` shared data filtered to 3ZERO; `/admin/upcoming` planned initiatives; `/admin/reports` analytics; `/admin/reports/3zero` cluster-oriented report.

## Administrator only

`/admin/clubs/new`; `/admin/clubs/:id/edit`; `/admin/clubs/:id/members` (linked club editor); `/admin/upcoming/new`; `/admin/upcoming/:id/edit`; `/admin/exports` official preview and exports; `/admin/fields` field manager; `/admin/dropdowns` dropdown manager; `/admin/users`; `/admin/settings`; `/admin/audit`.

## API groups

- `/api/login`, `/api/logout`, `/api/me`: authenticated session and CSRF.
- `/api/public/home`, `/api/public/activities`, `/api/public/activities/:id`, `/api/public/clubs`, `/api/public/clubs/:id`, `/api/public/clubs/:id/logo`: published data.
- `/api/dashboard`, `/api/activities`, `/api/activities/:id`, `/api/activities/:id/submit`, `/api/activities/:id/review`, `/api/activities/:id/files`, `/api/files/:id`: activity workflow and private files.
- `/api/clubs`, `/api/clubs/:id`, `/api/clubs/:id/logo`, `/api/clubs/:id/members`, `/api/my-club`: clubs/members.
- `/api/upcoming`, `/api/upcoming/:id`, `/api/upcoming/:id/convert`: planned activities.
- `/api/fields`, `/api/fields/:id`, `/api/dropdowns`, `/api/dropdowns/:id`, `/api/users`, `/api/users/:id`, `/api/settings`, `/api/profile`, `/api/notifications`, `/api/notifications/:id/read`: account/configuration.
- `/api/reports`, `/api/exports/preview`, `/api/exports/download`, `/api/audit`: analytics, official output and source trail.
