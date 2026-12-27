# SCI Particle Genesis: page-load and sign-in behavior

Source: the existing V3.1 `static/hero3d.js` real WebGL 3D SCI emblem and particle assembly. The logo is the original SCI geometry, not a rotating flat PNG.

- **Every full page load/refresh** of homepage or sign-in starts a newly mounted particle animation at elapsed time zero, if WebGL is active and reduced-motion is not requested.
- The earlier `sessionStorage` key `sci-v3-intro-seen`, its suppression behavior and all visible **Replay Reveal** controls have been removed.
- Navigation and sign-in fields remain interactive during the animation; users may **Skip intro** or **Pause motion**. Ordinary SPA route changes do not replay the full hero intro automatically.
- `prefers-reduced-motion:reduce` suppresses the reconstruction and presents a legible final SCI emblem. A graphics-unavailable browser displays the authentic logo fallback.
- The renderer unmounts and cleans up canvas resources on route changes, and the frame loop is stopped when appropriate.

**QA limit:** instrumented simulated WebGL tests verify buffers, draw calls, lifecycle controls and fresh-mount behavior; GPU-rendered animation and frame rate have **not** been visually verified in this container. On Windows 11, use Edge/Chrome with hardware acceleration to check F5 refresh twice, sign-in refresh, smooth particle-to-solid registration, Skip/Pause, reduced-motion and resource cleanup.
