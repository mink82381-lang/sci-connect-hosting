# SCI Connect V3.1 — QA Report

## Executed checks

| Area | Result | Method |
|---|---|---|
| FastAPI, auth, workflow, reporting and XLSX/CSV | PASS — six existing test cases | `python -m pytest tests/test_smoke.py -q` |
| Public/student/admin render output | PASS — 36 routes | `node tests/ui_render_smoke.cjs` with server on port 8765 |
| Homepage particle/WebGL lifecycle | PASS — simulated API only | `node tests/genesis_engine_smoke.cjs` |
| Sign-in 3D particle/WebGL lifecycle | PASS — simulated API only | `node tests/genesis_signin_smoke.cjs` |
| New JavaScript syntax | PASS | `node --check` on app, hero and FAQ JS |
| Sign-in layout desktop (1440×900) | PASS | Chromium offline DOM + stylesheet preview; no horizontal overflow, no page errors |
| Sign-in layout mobile (390×844) | PASS | Chromium offline DOM + stylesheet preview; no horizontal overflow, no page errors |
| FAQ widget | PASS for script-loaded offline DOM | Open, submit known/unknown prompts, show responses, escape malicious HTML as text, no script execution/page errors |
| 3D actual Windows GPU appearance and motion performance | **NOT VERIFIED** | Chromium could not navigate to localhost and did not expose usable WebGL context |
| Full browser sign-in flow against live API | **NOT VERIFIED** | Same browser networking restriction; FastAPI endpoint covered by integration tests |

The screenshots in `docs/previews-v31/` show the actual HTML/CSS loaded offline in Chromium with the **fallback** emblem. They do not prove the real WebGL animation. The GPU mock checks verify shader/buffer and control wiring only.

## Windows 11 acceptance checklist

1. On a GPU-enabled Edge/Chrome, open `/sign-in`, verify particles visibly converge into the exact 3D SCI emblem, then observe slow rotation.
2. Replay, skip, pause/resume, and drag the sign-in emblem; sign-in inputs must remain usable during animation.
3. Open SCI Bot from sign-in and other routes; test typing, suggested questions, expressions, correct links and closing via Escape.
4. Test at widths 390px, 768px, 1024px and desktop. Ensure no clipped sign-in button or chatbot input.
5. Sign in as demo student and reviewer/admin; verify submissions, review actions and private record access stay correct.
6. Download USR/KTP and 3ZERO CSV/XLSX; verify official headers and approved-only records.
7. Check reduced-motion and WebGL-disabled fallback, browser back navigation, cleanup and CPU/GPU use.

## Release assessment

A **local review build** that preserves the V3 workflows. Further GPU/device QA, security and institutional acceptance are required before deployment with real student data.
