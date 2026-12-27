# SCI Connect V3 — Institutional motion & visual design system

## Concept

**SCI / GENESIS** — “From individual ideas to one connected computing community.” Dark cinematic public storytelling contrasts with efficient pearl-white operational workspaces. All activity metrics and club identities are drawn from the existing authorized SCI endpoints. Only approved/published records are public; no fabricated achievements or external stock photos are presented as SCI events.

## Brand palette

| Token | Hex | Use |
|---|---|---|
| Ink | `#14291E` | Headlines and dark institutional copy |
| Deep stage | `#07150F` | Hero and immersive backgrounds |
| Forest | `#237346` | Primary actions and accents |
| SCI green | `#49A96B` | Authentic symbol and highlights |
| Mint | `#CAF3D6` | Reflection/highlight accents |
| Pearl | `#F5FAF6` | Reading/work surfaces |
| Mist | `#DAEAE0` | Borders and dividers |

Design variables live in `static/v3.css`. System type stack: Segoe UI Variable / Segoe UI / Arial. No copyrighted font assets are bundled, and the runtime does not require Google Fonts. Typography uses large editorial headings in the public site and smaller, clear tables/form labels in the portal. Focus indicators are visible across themes.

## Layout architecture

- Hero: central volumetric SCI emblem and four authored layers of activity cards, ambient circles with depth, impactful centred statement. Institutional CTA, accessible skip/replay/pause controls always available.
- Public impact: restrained statistical ledger, clear demo annotation.
- Activity journal: type-aware cards and an oversized featured record in the public directory.
- Selected activity gallery: CSS-perspective overlap with a focused central record, manual previous/next controls, keyboard arrow-key support, mobile native horizontal-snap deck.
- 3ZERO mission: three distinctive mission panels, meaningful destinations.
- Club listings: editorial featured club variant plus consistent accessible detail cards.
- Public inner headers: dark institutional chapter framing with oversized letterforms; detail pages preserve metadata readability.
- Student/admin: refined navigation shell; large but shallow branded page headers, compact metric cards, sticky data-table headers, clear status chips, grouped forms and calm review/export workflows.

## Motion grammar

- Brand entrance: 6.6-second sequence once per tab session, replayable and skippable.
- CTAs/buttons: small lift (~1px), 180–240 ms.
- Featured cards: controlled elevation and perspective; no autoplay or scroll hijacking.
- Work forms/tables: no ambient motion behind the data.
- Reduced-motion: transitions and CSS animations disabled, 3D scene begins complete.

## Responsive goals

Tested using static layout snapshots at 1440 px and 390 px: no page-level horizontal overflow. At <=700px, the spatial carousel becomes a native overflow/snap list, public cards become a single-column grid, and the original responsive sidebar collapses. Tablet responsive CSS included at <=960 and <=1190 px; exact 320/768/1024 real-device acceptance remains necessary.

## Reference access and provenance

The two Pinterest shortened links supplied for V3 (`https://pin.it/7bK42kNRk` and `https://pin.it/1ou2VPNcN`) could not be opened through the provided browser tool because their redirects were blocked. No claim of frame-accurate recreation is made. The designs interpret the user's written particle-reconstruction request and the earlier attached overlapping-card example. The logo shape comes from the preserved V2 project; the SCI Awards ceremony itself is not modified.
