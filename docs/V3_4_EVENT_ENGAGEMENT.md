# V3.4 — Registration, QR Check-in, Attendance, Feedback and Participation PDFs

## Participant journey

An SCI admin may enable registration for an approved, published, upcoming event. A logged-in SCI student/lecturer or authorized staff member opens the event and registers. Registration is idempotent for that user/event and respects the configured capacity and deadline. The participant can view `/portal/tickets`, open a private ticket, and show the QR SVG to authorized event staff. Registration alone is not attendance; a signed check-in action is required.

## Tables

- `event_engagement`: settings per approved event: `registration_open`, `capacity`, `registered_count`, `close_at`, `feedback_open`, `certificates_enabled`.
- `event_registrations`: one ticket record per event/user, checked-in timestamp, actor and ticket state. Unique database constraint blocks duplicate participation tickets.
- `event_feedback`: one optional 1–5 rating and sanitized comment per check-in.

## Security design

- Private QR code format: `SCI-{registrationId}-{HMAC_SHA256(registrationId:eventId:userId, key)[:32]}`. The underlying signing secret lives in `data/.ticket-signing-key`, is randomly generated, and must be backed up with database and uploads. The token contains no plaintext email or identity data.
- The QR SVG endpoint is authenticated and limited to ticket owner or authorized SCI reviewer/admin. Headers signal private/no-store caching.
- Only SCI reviewer/admin roles may inspect registered participant rosters or confirm attendance. Server verifies HMAC signatures with constant-time comparison and rejects inactive/unrecognized tokens.
- Capacity reservations use atomic SQL count updates, and the uniqueness constraint prevents a duplicate registration per event/account. An idempotent column-migration and startup reconciliation protect previously created V3.6 preview databases.
- Non-demo check-in is restricted to the event window (2h before start through 6h after end). The explicitly marked local demo mode relaxes this solely to enable immediate workflow simulations; it is not an AIU policy.
- Actual post-event verification is separate from attendance. A checked-in person is not automatically counted as a verified **external beneficiary**.

## User interfaces

- Public upcoming detail: **Register** or a clear registration-closed state.
- Student/lecturer: **My Event Tickets**, ticket QR, optional feedback, gated PDF participation acknowledgement.
- Admin/reviewer: **Event Registration & Attendance**, capacity/on-off controls, roster, scanner (native BarcodeDetector when available), manual QR code fallback, checked-in counts and rating distribution.
- All actions are backed by APIs. A broken camera permission should show a clear error and allow manual code entry.

## Optional participation document

`/api/ecosystem/tickets/{id}/certificate` creates a ReportLab PDF only after confirmed check-in, event completion, and enabled certificates. It clearly states **local SCI Connect participation record / not an official academic credential**. No official university signature or stamp is fabricated. For an official AIU-approved certificate workflow, require verified signatories, approved templates and formal institutional review.

## Outstanding production steps

- Formal venue staff allocation, camera support in actual device browsers, ticket revocation/transfer rules, accessibility review, anti-reuse venue policies, university privacy notice, and full transaction concurrency stress tests.
- Consider rate limiting signed-code guesses before internet exposure; current deployment is localhost only.
