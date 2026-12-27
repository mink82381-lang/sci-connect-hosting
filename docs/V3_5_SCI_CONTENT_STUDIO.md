# V3.5 — SCI Content Studio, Image Library and FAQ Administration

## What the visual editor can edit

At `/admin/content-studio`, an SCI administrator sees a responsive website iframe preview and a list of editable homepage regions. Selected regions include hero headline, supporting copy, introductory eyebrow, top announcement, activity journal heading, section description, published hero background media, and the background image focal position.

Clicking an editable element in the same-origin website preview chooses the corresponding field. Changes are made in a structured editor with **Save Draft** and **Publish to Website** actions. The preview may be switched between desktop and mobile width. Images use a normal CSS `object-fit: cover` container and **horizontal/vertical focal-point sliders**; the original uploaded bytes are never distorted or destructively cropped by this adjustment.

This is a **selected-content, click-to-edit homepage CMS**, not an unrestricted drag-and-drop builder for every element of every route. The actual forms and approval APIs remain outside editorial control for security.

## Publishing safeguards

- `content_blocks` has independent published and draft text plus optimistic version number. Publishing happens through a role-protected server action, not an in-browser simulation.
- `media_assets` records uploaded image, owner, MIME and publish status. Supported image types: PNG, JPEG, WebP; maximum image size 6 MB. Pillow validates file image content before storage; users should upload only permitted SCI material and obtain required photo consent.
- Private draft images cannot be accessed publicly. Admins can set meaningful alt text and explicitly publish an image before choosing it as public hero media.
- The original SCI identity/logo material and WebGL stage remain separate; the editor cannot replace the authentic logo with an arbitrary uploaded image.
- User input is rendered as text, rather than permitted arbitrary JavaScript or HTML. URLs are protected by server rules.

## Club pages and FAQ

The existing V3.2/V3.1 admin Club Manager continues to edit club names, advisors, 3ZERO cluster, status, membership and club branding. FAQ content remains managed via existing `/admin/scibot-knowledge`. These are linked administrative areas, not yet editable inside the live homepage iframe.

## Design-language guardrails

Keep the real SCI green/mint/pearl identity. Use an academic, editorial voice. Replace placeholders with real approved SCI photos, never imply a stock image depicts an actual SCI event. Alt text must describe the image; do not use logo/mascot as decoration where it obscures controls. Dark-mode public effects should not spill into data-heavy admin screens.

## Limitations

The actual iframe live-preview and published image adjustment require a real browser test on Windows. Isolated HTML screenshot checks verify the layout but do not prove every click path inside an iframe or webcam functionality. No mass media optimization/transcoding pipeline, content scheduling, or edit-anywhere website builder is included.
