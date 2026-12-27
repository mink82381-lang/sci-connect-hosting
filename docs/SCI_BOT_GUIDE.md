# SCI Bot — FAQ Assistant Implementation

## User-facing scope

The mascot-based widget is visible across the public website, sign-in, student workspace and admin workspace. Its launcher opens a compact panel with suggestions and a free-text FAQ entry. It switches expressions according to state: `welcome`, `thinking`, `answer`, `unsure`, `success`, `sorry`. The six optimized transparent WebP files are stored under `static/assets/scibot/`.

The assistant is a **local FAQ helper, not a generative AI chatbot**. It never looks up, stores or sends messages to an external AI endpoint. The input is restricted to 280 characters; user messages are added through `textContent` instead of rendering arbitrary HTML. Answers are factual descriptions of the existing SCI Connect routes and workflows, not claims about unverified university policy. Unknown questions return a clear uncertainty message.

## Files

- `static/scibot.js`: FAQ rules, role-aware links, response images, widget DOM, keyboard handling
- `static/scibot.css`: accessible panel, launcher, responsive layout and motion preferences
- `static/assets/scibot/`: six mascot image states
- `static/app.js`: calls `window.SCI_BOT.mount()` and `window.SCI_BOT.setRole()` after route rendering
- `static/index.html`: loads the widget scripts and CSS

## How to add new FAQs

Modify `const faq=[...]` inside `static/scibot.js`. Each entry defines a key, one or more JavaScript regular-expression matchers (`tests`), a factual answer (`text`), a real internal route (`route`), a link label (`label`) and an optional access role (`role`). The first matching rule wins, so specific intents should appear ahead of general words such as `activities` or `club`. Route the question to real screens; do not invent features.

When the user is anonymous and the target requires authentication, links go to `/sign-in?next=<target>`. Export links are shown only to authorized staff. This is a client-side UX aid; actual enforcement remains on the protected FastAPI endpoints.

## Future AI integration

An institutionally approved upgrade could connect an FAQ knowledge base and authenticated access controls to an AI service through server-side endpoints. Do not send account credentials or personally identifying records to an external model; enable source-grounded answers, approval of content, rate limits, abuse controls and privacy governance. Keep the deterministic FAQ fallback when the AI service is unavailable.

## Expected behavior

- Launcher: opens/closes independently of SPA route changes
- Suggested prompts: about SCI, activities, submission, 3ZERO clubs
- Explaining: activity, club or reporting instruction
- Success: status or export guidance when a recognized answer is available, not confirmation that an action was completed
- Unsure: answer is not available in the current knowledge list
- Reduced motion: avoids decorative animation and responds immediately
- Escape: closes the panel and restores focus to the launcher
