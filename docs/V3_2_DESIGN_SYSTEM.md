# SCI Alive — V3.2 interface and mascot language

## Authentic palette

- Deep ink `#14291E`; forest green `#237346`; SCI green `#49A96B`; mint `#CAF3D6`; pearl `#F5FAF6`; mist `#DAEAE0`.
- Public-facing pages may use the deep forest cinematic sections, illustrated overlapping event content, refined light surfaces and original SCI imagery.
- Workspaces use clearer off-white panels, green administrative navigation, distinct status pills and purposeful data density. Never sacrifice form readability or control access for animated effects.

## Components

- Student/lecturer dashboard: dark hero, actionable My Proposals queue, pending/approved/due count, contextual mascot guidance.
- Admin dashboard: high-contrast review queue, pending decisions, reports due and focused actions.
- Proposal editor: seven clear steps, protected file uploads, itemized budget rows, server autosave status and final review.
- Event detail: separable **proposal decision**, **operational event state**, **verified report state**. Avoid ambiguous single `approved` status.
- Official export: template selector with 2025, 2026, V3.1 legacy USR/KTP and 3ZERO; preview, then CSV/XLSX.

## SCI Bot mascot

- Six original assets in `static/assets/scibot/`: `welcome`, `thinking`, `answer`, `unsure`, `success`, `sorry`.
- The bot inhabits a **viewport-edge launcher** outside normal content-flow sections, not a Windows desktop overlay. Bot images also appear beside selected form guidance and on sign-in.
- Small floating animation and light sparkle effects; no automatic speech/audio. Expression changes reflect response state. Important successes only trigger after the backend confirms an action.
- All assets are 2D transparent 3D-styled renders, **not** rigged 3D character animation. Face and hand movements are illustrated poses, with CSS-level soft movement and expression swapping.
- Reduced-motion styles remove idle bobbing and sparkles. On mobile the bot is smaller and the FAQ panel fits the viewport. Keep it clear of primary controls.
- FAQ advice is general, deterministic and curated through a role-protected admin panel. It cannot grant approval, see other users' private data, or invent SCI policy.
