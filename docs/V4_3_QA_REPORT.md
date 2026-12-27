# SCI Connect V4.3 — QA and Limitations

**Scope:** V4.2 functional platform plus original SCI video signal backgrounds, controlled page motion, chatbot greeting and route lifecycle. This is a local review build, **not** a production deployment.

### Verified in the container

- Backend regression (from V4.2 source): **20 passed**, 4 framework deprecation warnings.
- New motion source checks: **3 passed**, including MP4 validity, silent track and actual changed video frames.
- Original route-output test: **36 public/student/admin routes passed**.
- V3.2 routes: **14 passed**.
- Event ecosystem routes: **11 passed**.
- V4.2 expanded routes: **10 passed**.
- Media HTTP asset retrieval: returned **200**, actual local MP4 file bytes.
- Offline Chromium DOM interaction: **5 cases passed**, covering desktop home, mobile poster, reduced motion, sign-in, activity masthead, video pause button and cleanup.
- Offline static-layout screenshots: desktop/mobile home and sign-in, desktop public activities, **no horizontal overflow** in tested widths.
- Script syntax: `node --check` passed for modified scripts; MP4 `ffprobe` confirms 8-second H.264 video without audio.

### Not verified

- Chromium direct navigation to localhost is blocked by the container (`net::ERR_BLOCKED_BY_ADMINISTRATOR`), so full live-browser data/animation integration cannot be claimed.
- WebGL SCI logo's real GPU motion, animated MP4 playback/fps and simultaneous 3D+video power impact need final checks on Windows Edge or Chrome.
- Camera QR attendance and mobile install flows are existing V4.2 capabilities and require hardware verification separately.

### Upgrade safety

No database schema migration, account changes, backend API changes, user-data imports or changes to the official Excel export templates. For existing V4.2 deployments, keep the old folder and data and follow the included migration helper; do not overwrite a populated database with the new demo database.
