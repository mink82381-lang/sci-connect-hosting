# SCI event proposal and approval workflow

## Phases and decisions

1. **Draft:** Any authorized student or lecturer creates a private proposal. Draft form sections cover identity, organizer, schedule, purpose, expected beneficiaries, projected budget, protected files, and declaration.
2. **Submitted:** The system validates required fields and creates a versioned, auditable request. Owner cannot edit while under review.
3. **Changes requested:** A reviewer/administrator adds a written reason; owner can revise and resubmit. Previous decisions stay in review history.
4. **Approved:** An **administrator** confirms final classification and optional publication. Exactly one linked `ApprovedEvent` is created. Approved ≠ held and does not contribute to verified totals.
5. **Rejected:** Administrator records the reason; owner receives a notification. Record is retained, not deleted.
6. **Post-event report:** After actual occurrence, owner confirms the event was held, supplies actual end/start dates, evidence URL or upload, outcomes, beneficiaries and actual funding.
7. **Verification:** Authorized administrator checks evidence, confirms or requests changes. Only **verified** reports create a legacy approved activity row available to the original SCI report pipeline. Repeated approvals/verification do not create duplicates.

| Actor | Create/edit own draft | Read other proposals | Request revisions | Final approve/reject | Verify post-event | Official download |
|---|---|---|---|---|---|---|
| Student | Yes | No | No | No | No | No |
| Lecturer | Yes | No | No | No | No | No |
| Reviewer | Own draft where permitted | SCI review queue | Yes | No | No (admin required) | Restricted |
| Administrator | Yes, per existing role | Yes | Yes | Yes | Yes | Yes |
| Anonymous | No | No | No | No | No | No |

Enforced server-side with authenticated session, CSRF, role and ownership validation. A nonmember student cannot represent a 3ZERO club. Student and lecturer roles are distinct; lecturer accounts must be created by an authorized administrator.

**Data model:** `EventProposal`, `ProposalVersion`, `ProposalReview`, `ProposalAttachment`, `ApprovedEvent`, `PostEventReport` and `ReportVerification`, as additive entities. The legacy `Activity` table remains intact. A verified V3.2 event is linked to a new actual completed activity, while historical V3.1 records are not retroactively reinterpreted.

**Institutional sign-off still required:** exact lecturer endorsement stages, final university authority hierarchy, required document policy, reporting cutoff and publication rules. The workbook is not evidence of who must grant official approval.
