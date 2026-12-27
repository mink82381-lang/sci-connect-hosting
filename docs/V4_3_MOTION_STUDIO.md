# SCI Connect V4.3 — SCI Signal Motion Studio

## Artistic direction

The video is an **original, procedural SCI-themed loop**, visually communicating connected computing, innovation and collaborative flow rather than portraying fictional SCI campus events. It is dark forest green (#14291E / #237346), mint light (#CAF3D6 / #49A96B), kinetic circuit tracks, data pulses, glowing nodes and a perspective computation grid. Designed to sit **behind** the existing real 3D SCI logo, never replacing it.

- Source: `scripts/generate_motion_background.py`. Offline-generated specifically for the project, no external stock media used.
- Runtime: `static/assets/motion/sci-signal-loop.mp4`, 960×540 H.264, 20 fps, 8 seconds, silent, muted autoplay loop. Matching JPEG poster.
- Visual placement: homepage cinematic stage; sign-in branded left panel; activity/club/about public mastheads. The public directory pages receive the video layer at render time. Student/admin forms, protected documents, and tables remain clean and static.
- Secondary effects: SCI kinetic type ribbon with actual navigation link, editorial scroll entrances, subtle glow focus on event cards, small hover greeting for the existing SCI Bot, confirmed-save toast micro-feedback and restrained timeline hover highlights.

## Performance and accessibility

- Desktop browsers play muted inline video behind a dark tint. `preload=none`, then load only when a non-reduced-motion desktop viewport is eligible.
- Less-than-or-equal 600px wide: poster-only by default; reduces video/battery load on mobile.
- `prefers-reduced-motion: reduce`: no video; static poster; kinetic type animation stopped; no hover bob effects.
- `navigator.connection.saveData`: poster-only.
- When the page is hidden or the video is offscreen: video pauses. When the route changes: the prior video src is detached, previous intersection observers disconnected, and a new stage is created if needed.
- **Pause background / Play background** toggles the video globally for the current browser; preference stored in localStorage. **Pause motion** in the original SCI hero separately controls the 3D logo. No audio is played by default, and there is no click-to-enable sound.
- Videos are decorative (`aria-hidden`) with meaningful heading and underlying content in HTML. Video failure leaves the static branded poster.
- Service worker caches the poster and motion stylesheet/script, **not** the video, so page shell remains safe/offline and data isn't cached.

## How to customize the visual

To change imagery without altering code: replace `static/assets/motion/sci-signal-loop.mp4` with another correctly encoded, silent, `loop`-friendly video and update the matching `sci-signal-poster.jpg`. Keep the correct filenames. Or edit the generator's stream count/colors/pulses and rerun with `python scripts/generate_motion_background.py` **in a developer environment** with OpenCV, numpy, and FFmpeg. End users need no extra dependencies.

## Runtime diagnostics

In a browser developer console: `SCI_MOTION.status()` exposes the active route, current video count, stored pause preference, reduced-motion state, Data Saver state and mobile poster mode. It contains no personal data.

## Production notes

The provided preview screenshots are static layout captures with the poster; they are not evidence of successful live GPU animation. A final sign-off should visually inspect the moving MP4, actual WebGL particle logo and device performance in Windows Chrome/Edge, verify no clipping or audio, and measure frame rates on real target hardware. The V4.2 functionality and DB schema have not changed.
