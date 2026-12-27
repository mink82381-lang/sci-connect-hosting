# V3.3 — Event Command Center & Proposal Workflow

## Purpose

Move from a simple proposal queue into a usable SCI planning workflow without confusing **approval** with **event completion**. The existing V3.2 proposal workflow stays authoritative: user-created draft → submitted → admin review → approved/rejected/changes requested → linked planned event → actual post-event report → independent verification. Approvals do not inflate verified beneficiary totals.

## Built pages and functions

1. **Event Calendar:** `/calendar` (public), `/portal/calendar` (student/lecturer), and `/admin/calendar` (staff). Query parameters `view=month|week|agenda` and `anchor=YYYY-MM-DD` keep calendar navigation shareable. Public users see only approved published upcoming events. Staff can see the wider approved-event list. The source is `GET /api/ecosystem/calendar`.
2. **Venue scheduling warning:** The guided proposal form offers a **Check venue dates** control. It checks a normalized, exact venue name and overlapping time interval against approved events using `GET /api/ecosystem/conflicts`. A warning **does not** constitute a confirmed room reservation or integration with AIU booking services. Private event titles are not exposed to ordinary users through the warning.
3. **Smart templates:** Authorized SCI admins add/enable proposal templates at `/admin/proposal-templates`; students and lecturers select a prefill template in the existing seven-step proposal form. Templates never automatically satisfy required attachment/declaration checks or bypass approval. `GET/POST/PATCH /api/ecosystem/templates` are the data source.
4. **Budget arithmetic:** Quantities × unit cost accumulate into **itemized planned costs**; separate projected external + own funding totals are displayed. When planned costs exceed projected funding, the form labels a **potential shortfall**. These numbers are advisory until post-event verification.
5. **Readiness suggestions:** `GET /api/ecosystem/readiness/{proposal_id}` calculates a deterministic completeness score and missing fields for an authorized saved proposal. The UI explains practical checks without suggesting approval is guaranteed.
6. **Visual progress:** Student and authorized administrator proposal pages show the persisted progression: Draft → Submitted → SCI Review → Approved Event → Verified Impact. `Changes requested` is highlighted distinctly, and historical reviewer decisions remain visible in the original V3.2 timeline.
7. **Notifications and reminders:** Approved/revision decisions continue to notify applicants. The new idempotent reminder sweep watches proposals awaiting review for at least 3 days and approved proposals with post-event reports overdue by at least 3 days. This is an in-app notification feature, **not email**, and only runs while the app is open.

## Design and usability

- Month/week/agenda switchers and directional buttons are keyboard-operable links.
- Users can navigate to event detail from calendar cards. Month events are summarized, with a `+more` indicator when overloaded.
- Forms preserve the existing server-side autosave, version checks and document upload protections.
- The new success fleck and approval timeline animations are restrained and disabled by reduced-motion preferences.
- Approvals and status changes remain backend transactions, never just client-side colored badges.

## Known boundaries

- No AIU room booking or confirmed availability integration; conflict detection uses only existing approved SCI records.
- No external Google/Outlook Calendar synchronization or RSVP email invitations.
- Proposals and events are stored with original local ISO dates/times and displayed in local Malaysian time; school must define a formal academic calendar before launch.
- Weekly, monthly and agenda views do not promise a complete enterprise scheduling engine; they are the requested functional first implementation.
