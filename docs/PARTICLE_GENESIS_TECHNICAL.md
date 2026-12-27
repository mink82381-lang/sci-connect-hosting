# Particle Genesis — Technical implementation, V3

## Source/geometry

`static/hero3d.js` retains the same geometry-generation function from V2. It builds the two authentic slanted SCI strokes with thickness, bevel/sidewalls, an open annulus, and the dot. The exported original V2 OBJ/MTL is preserved under `static/assets/`. Geometry is **not recreated by text glyphs or a rotating image**. The final solid mesh uses the same vertex/normal/color buffers and the same yaw/pitch matrices as the V2 WebGL model.

For the particle target, `sampledPoints(model, n)` calculates the surface area of each triangle in the existing mesh, generates a cumulative area distribution, samples triangles by area via binary search, and uses square-root barycentric sampling to distribute points uniformly across their surface. Each particle gets its own start position on a dispersed 3D shell, surface destination, seeded arrival delay/velocity modifier, color and swirl offset. `Float32Array` buffers are retained for the lifetime of the scene. The buffers are uploaded once as GL_STATIC_DRAW, not reuploaded every animation frame. A single `drawArrays(gl.POINTS,...)` renders the cloud each frame, and the solid mesh is rendered as triangles in a second shader program.

## Timeline / scene registration

Duration: **6600 ms**, frame-time driven. The code maps this onto normalized `uProgress`:

1. 0–~18%: ambient ignition and particle appearance, already dispersed across three-dimensional space.
2. ~10–~78%: progressive per-particle magnetic gathering, with staggered delays and damped swirl.
3. ~70–~90%: point cloud settles onto sampled triangle surfaces of the authentic emblem.
4. ~72–~96%: lit solid front/side/back geometry cross-materializes in the **same coordinate frame**, while the point cloud dissolves.
5. >~99%: no more point-cloud draw; only the real lit 3D mesh is rendered, rotating gently when animation is not paused.

The materialization blends particles with the final solid mesh. This is a justified material transition rather than substituting a PNG. Camera perspective is implemented in the vertex shaders and is common to both render programs. The solid logo has directional/secondary lighting, normal-based specularity and rim shading. Polygon accuracy is checked by shared geometry construction, not by visual matching to arbitrary new strokes.

## Performance and device treatment

- Desktop: 18,500 particle destinations, no per-particle JavaScript animation loop.
- Tablet: 10,000 particles.
- Mobile: 3,000 on lower-end devices; otherwise 6,500.
- Device-pixel ratio capped at 1.6 desktop / 1.25 mobile.
- While offscreen or tab-hidden, animation-frame scheduling is paused. On route change, `SCI3D.unmount()` cancels frames, aborts event handlers, disconnects IntersectionObserver and deletes GPU buffers/shaders/programs.
- The renderer does not load remotely hosted Three.js or any external WebGL dependency.
- Deterministic seed means replay uses the same coherent geometry and start positions.

## Controls

- **Skip intro:** jumps the timeline to the final fully materialized 3D mesh.
- **Replay reveal:** resets timeline and angle; can be used repeatedly without adding canvases or event loops.
- **Pause/Resume:** freezes time in the assembly or after the solid state.
- **Drag:** adjusts the actual mesh/particle yaw, with pointer capture and a bounded pitch response.
- **Fresh tab/session:** intro plays once. An ephemeral `sessionStorage` marker prevents forced replay on every route. Access is wrapped in `try`/`catch` to work on locked-down browsers.
- **Reduced motion:** starts at the completed emblem with animation paused. Explicit replay remains user-controlled.
- **No WebGL/context lost:** falls back to the authentic transparent SCI logo with a restrained motion option. The content/links remain accessible, and Replay gives a minor CSS fallback visual, not a false claim of GPU effects.
- A read-only `window.SCI3D.status()` diagnostics object reports rendering mode, particle count, phase, ready/paused and frame count.

## Browser validation status

The CI/sandbox browser can render Chromium HTML/CSS using static supplied markup, but localhost navigation returns `ERR_BLOCKED_BY_ADMINISTRATOR`, and its canvas environment does not provide WebGL. The deterministic WebGL mock validates 18,500 target-point buffer allocation and GL point drawing, Skip, Replay, Pause and resource release; **the mock cannot validate GLSL visual output, real FPS, color grading or mesh registration on GPU**. The actual particle animation must be witnessed and accepted on Edge/Chrome with WebGL enabled on a real Windows system. See `V3_QA_REPORT.md`.
