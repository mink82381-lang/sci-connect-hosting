# V3.6 — SCI Intelligence, Design System and Animation Vocabulary

## Intelligence: factual, rule-based, source-linked

`/admin/intelligence` uses actual records from the SQLite database and a year filter. It reports proposal counts and decisions, approved future events, attendance registrations and check-ins, feedback response counts, and **verified** post-event beneficiaries and monetary totals. Values labeled projected or planned never substitute for confirmed actual results. The dashboard links its sources to authorized proposal/event/review pages.

The completeness engine scores required fields and suggests steps that a student can perform before submission. Venue warnings compare approved event periods and recorded venue names only; this is not a booking engine or predictive model. Proposal review timing is calculated from persisted timestamps. No AI model or automated acceptance/rejection is used. Never claim uncertainty-free recommendations or AIU official approval.

## SCI Glass Motion visual tokens

| Token | Example | Role |
|---|---|---|
| Deep ink | `#14291E` | Typography, cinematic contrasts |
| Forest | `#237346` | Institutional controls |
| SCI green | `#49A96B` | Brand accents and success motion |
| Mint | `#CAF3D6` | Edge lighting and subtle particles |
| Pearl | `#F5FAF6` | High-readability data surfaces |
| Mist | `#DAEAE0` | Borders and low-contrast surfaces |

### Motion implemented

- **Authentic SCI 3D logo:** existing particle-to-volumetric-geometry assembly runs on every full document refresh at homepage/sign-in when WebGL is available, then slowly rotates. Skip/Pause and reduced-motion fallback are retained. No Replay button or seen-before suppression.
- **SCI Bot:** all six approved transparent mascot emotion assets remain and are triggered on appropriate actions. Gentle floating and occasional mint motes are decorative, controlled CSS effects. They are **not a skeletal 3D character rig**.
- **Cards:** hover perspective/tilt of a few degrees, returning to rest when pointer leaves. Keyboard links maintain focus outlines; no mandatory hover.
- **Successful actions:** brief mint-green flecks and a mascot success reaction only after the server confirms saving/approval-related actions. Errors never use the success animation.
- **Approval stages:** clear visual stepper derived from persisted status, with CSS emphasis. Review details remain readable.
- **Charts:** initial growth/reveal effects, static counts after data load, and accessible textual summaries. No false continually updating counters.
- **Navigation:** SPA route transition with a lightweight loading surface; no logo full-intro replay on normal internal route changes. Direct hard reload resets the logo appropriately.

All optional effects should honor `prefers-reduced-motion`, and bot motion should never block important text fields or staff decisions. The default student/admin forms are intentionally calmer than the public website.

## Performance / QA limitation

The custom GPU particle engine has mock/instrumented tests for buffer creation, point draw calls, skip, pause and resource cleanup. The test execution environment could not provide an actual accelerated WebGL browser scene. The real 3D animation, frame rates, visual registration of particle → mesh, camera scanning, and arbitrary device GPU behavior **must be checked on Windows Edge/Chrome and representative phones** before production sign-off. A static fallback screenshot cannot prove a true live GPU render.
