# Visions operator design system

**E · Design system specification**  
Target the existing React/TypeScript/Vite operator application. The English engineering applications and Grafana retain their own styles. The following values are proposed implementation tokens, not measurements of the mockups. [Plan](VISIONS_REDESIGN_MASTER_PLAN.md) · [Current stylesheet](../../operator/src/style.css) · [Timeline stylesheet](../../operator/src/timeline.css)

## Reading the approved references

All nine supplied PNGs are 1448 × 1086. Use [00 · approved primary](../../visions-final-design-references/design/references/00-approved-primary.png) as the reference at design review. Its narrow right navigation, dominant row list, small natural portrait at the leading edge, localized selected tint and narrower left inspector communicate the active decision without a video wall. The inspector places the reference, camera context, recent sightings and an explicit video action in reading order. Preserve that relationship at other aspect ratios. Prefer single separators to the mockup's repeated card outlines. When nothing is selected the inspector contributes no reserved width.

| Image | What to carry into Visions | Product adaptation |
|---|---|---|
| [01 · queue](../../visions-final-design-references/design/references/01-review-queue.png) | Lighter toolbar, compact name/portrait rows, quiet selected item, explicit lower video action. | Separate pending and approved populations. Use truthful cursor controls rather than invented page counts. |
| [02 · identities](../../visions-final-design-references/design/references/02-identities.png) | Scan a stable identity list and explore one subject in place. | Current reviewed data can produce one person row. Employment details and stable unknown IDs require authoritative data. |
| [03 · profile](../../visions-final-design-references/design/references/03-identity-profile.png) | Portrait-led detail and distinct observation/video areas. | Pair the exact reference with the actual crop; label cosine «امتیاز شباهت». Do not copy the illustrated percentage or metric tiles. |
| [04 · search](../../visions-final-design-references/design/references/04-search.png) | Query above ranked rows, selected visual comparison, progressive evidence. | Implement the supported image probe and choose-face flow. Results today are candidate appearances. |
| [05 · cameras](../../visions-final-design-references/design/references/05-cameras.png) and [06 · detail](../../visions-final-design-references/design/references/06-camera-details.png) | Source list, one chosen context, turning from a camera to its people/evidence. | Start with source IDs and available timestamps. A selected camera can open one viewer. Location names and management need a registry. |
| [07 · reports](../../visions-final-design-references/design/references/07-reports.png) and [08 · settings](../../visions-final-design-references/design/references/08-settings.png) | Restrained charts, grouped controls and short labels if these jobs are commissioned. | Do not expose mock analytics, personal accounts, API keys or named provider integration. |
| Gallery and overview | The supplied [reference manifest](../../visions-final-design-references/design/references/README.md) explicitly omits dedicated screens. | Reuse portrait rhythm for enrollment and the identity landing for daily work. |

Cosmos suggests letting a chosen image lead the eye. Apply that to one representative crop, not a gallery of repeated frames. Linear's UI redesign illustrates how less prominent navigation brings content forward; Notion's sidebar shows how secondary destinations can remain reachable without taking top billing. Apple's sidebar guidance supports adapting navigation when width is constrained. These inform placement and hierarchy; the approved Persian images govern art direction. [Cosmos](https://www.cosmos.so/) · [Linear design notes](https://linear.app/now/how-we-redesigned-the-linear-ui) · [Notion sidebar](https://www.notion.com/help/navigate-with-the-sidebar) · [Apple sidebar guidance](https://developer.apple.com/design/human-interface-guidelines/sidebars)

## Colors and surface hierarchy

Introduce semantic variables in the existing operator stylesheet. Alias current variables used by shared components before migrating individual selectors. Audit computed colors in dialogs, inputs, timeline, evidence labels, icons, video error overlays and document theme color. One light operator theme plus purpose-specific media-canvas tokens. No remote CSS, new UI kit or second competing token file.

| Role | Proposed value / usage |
|---|---|
| Page / primary surface / secondary surface | `#F8F9F8` / `#FFFFFF` / `#F3F5F3`. Use the page for workspace, white for content and secondary surface for grouped controls. |
| Text / supporting text | `#202522` / `#606B62`. Normal text on page has calculated contrast 14.75:1 / 5.27:1. The brief's `#737973` gives 4.22:1 on page and 4.46:1 on white. Reserve lighter gray for non-essential decoration. |
| Action / hover / selection | `#286345` / `#205238` / `#E8F0E9`. White on action 7.09:1, green on selection 6.10:1. Selected row also has a short leading marker and programmatic state. |
| Separator / necessary control boundary | `#E7EAE7` for passive dividers. `#68786B` for outlines that must be perceptible, 4.03:1 on selection. Never rely on a faint divider to identify a control. |
| Attention / error / neutral | Warning background `#F8EFE2`, text `#83581F` (5.45:1). `#A47736` is suitable for a non-text accent. Error text `#9E3D3D` (6.59:1 on white); `#B74E4E` as accent. Neutral background `#EFF0F0` with dark text. |
| Media / focus | Keep near-black behind actual footage. Use a high-contrast double outline or dark halo on the selected real face, verifiable on light and dark frames. Visible focus ring 2 px green plus 2 px contrasting offset; retain system outlines in forced-colors. |

Use green for selection, enabled primary action and a reviewed outcome with accompanying text. «پیشنهاد سامانه» or a genuine review-needed state can use restrained amber. «ناشناخته» is neutral. Reserve error red for failed operations. Preserve «کیفیت ناکافی» and an explicit reason when authorized. Keep a failed decode distinct from an unresolved identity. A status is text first. A read-only enrolled face, model proposal and human reviewer decision use different wording even when represented by the same portrait.

## Typography and direction

Choose **Vazirmatn**, already self-hosted as a variable WOFF2 (100–900), with its SIL Open Font License. The running page rendered it. Retain it at 400/500/600/700 with a system sans fallback. The source tree contains no licensed Peyda, Yekan Bakh or Dana assets. Those may be evaluated with licensed specimen files later, without blocking this plan. [Font and license](../../operator/public/font) · [Font declaration](../../operator/src/style.css) · [Document direction](../../operator/index.html)

| Element | Type size / line height | Rule |
|---|---|---|
| Page title | 24 / 36 px, 700 | One informative title at the right. |
| Section or inspector name | 18 / 30 px, 600 | Wrap names to two lines in detail. |
| Row name, body | 16 / 28 px, 600; 15 / 26 px, 400 | Strong name, ordinary evidence captions. |
| Controls, time and secondary labels | 14 / 24 px, 500 or 400 | Use at least 13 / 22 px for dense secondary metadata. Hide alternate timeline ticks at tight widths instead of shrinking below legibility. |

Use `lang=fa dir=rtl` on the document. Prefer CSS logical insets, borders and padding. Preserve Latin source IDs, GUIDs, filenames, media PTS, and technical score ranges with `bdi` or a local LTR span. Persian numerals and a named Tehran timezone for operator dates/times, show full date/time down to seconds on evidence. Make day changes explicit. For query filters parse the selected local time in the displayed zone and send an offset-aware instant. Keep source/recorder wall-clock estimates distinguishable from SQL ingestion time and elapsed media time. Seek bars increase in media time left to right. Mirror navigation chevrons only where their meaning follows reading order. Never mirror photographs, frame geometry, play symbols or time. Test Persian joiners, ی/ک, Persian and Latin digits, long IDs, truncation and font fallback in the browser.

## Layout, density and motion

Use the existing 4 px grid. Standard gaps 4, 8, 12, 16, 24, 32 px. Workspace padding 24–32 desktop, 16 compact/mobile. Rows 68–76 px desktop, at least 76 on mobile or grow for wrapped text; portrait 48–56 square with 8 px radius. Comparison tiles use square 96–144 px viewports with uncropped access to the saved face chip. Inspect originals at their intrinsic aspect ratio. Inputs/buttons 40 px desktop and at least 44 px touch. Icons 16–20 px, Lucide with consistent stroke, 44 px target on touch. Radii 6 px controls, 8 px portraits, 12 px floating pane/dialog. One rule between sections, no nested card stack. Reserve shadows for an overlapping dialog or sheet. Use neutral placeholders of fixed aspect ratio so loading does not shift text.

| CSS viewport | Right rail | Left inspector if selected | Central workspace |
|---|---|---|---|
| 1920 × 1080 | 216 px | 384 px | Flexible content, align row columns and limit excessive line length. |
| 1600 × 900 | 200 px | 352 px | Show name, count, last camera, time and relevant status. |
| 1440 × 900 | 184 px | 328 px | Match the primary reference's visual balance; fold secondary filters into one disclosure. |
| 1280 × 800 | 168 px | 304 px if list has ≥680 px usable width | Wrap toolbar or overlay the inspector when effective width falls below the floor. |
| 768–1279 px | Collapsible rail or labeled menu | Overlay drawer | Keep position; avoid a crushed split at zoom. |
| Below 768 px | Menu with labeled destinations | Full-width detail or full-height dialog | One primary scroll container. Rows keep face/name/time prominent, secondary line for camera/count. Back/Escape restores opener. |

Reserve only the regions currently open. Put the heading and toolbar above the list, align row columns across entries, avoid a decorative masthead. Do not auto-scroll to new observations. Maintain scroll, focus and selection while a notice such as «حضورهای تازه در دسترس است» appears. Derive a number only when the service supplies an accurate count. Use 160–200 ms opacity or small drawer transitions on user action. No animated skeleton shimmer or looping indicators. Respect `prefers-reduced-motion` by using immediate transitions. A loading message remains accessible without animation.

## Component ownership and migration

| Existing owner | Retain / evolve | Boundary |
|---|---|---|
| `Shell.tsx`, `main.tsx`, `navigation.ts` | Evolve the header to a responsive shell/right rail and optional context region. Reuse native utility dialog, document title, history codec and current-page state. | Shell owns layout, return context and focus, never gallery credentials or face grouping. |
| `Identified.tsx` | Extract representative row, list toolbar, three-session preview, comparison and history presentation where needed. Remove unconditional reserved pane and inline all-visits layout. | Row accepts a typed summary with its count unit and provenance. Detail owns the selected appearance and recorded reference. |
| `Gallery.tsx`, `ReferenceAppearances.tsx` | Share accessible portrait rendering, basic filtering, pagination and empty/error state. Keep independent enrollment rules and curated examples. | A shared thumbnail component receives a source and caption. It cannot resolve a person into a different reference. |
| `Inspector.tsx`, `Identified.tsx`, `playback.tsx`, `FaceOverlay.tsx`, `Timeline.tsx` | Share evidence captions, status/error primitives, return/focus and object-fit geometry where equivalent. Retain distinct interactive multi-face video selection and reviewed single-face measured overlay contracts. | Media owner knows PTS, orientation, selected ID, release/seek lifecycle. UI shell knows which appearance requested it. |
| `Health.tsx`, `Search.tsx`, `Detections.tsx`, `types.ts` and `hooks.ts` | Consolidate HTTP status presentation, labeled controls, result pagination, loading/stale/error and keyboard states. Deprecate generic network-only UI and duplicated panel framing as views migrate. | The shared hook may cancel a request or surface status. Domain pages decide whether a retry, filter reset or permission message is appropriate. |

Use native links/buttons for navigation/actions, label every icon-only control, aria-current on navigation and an accessible selected state on rows. Use semantic headings and a list of links/buttons rather than an ARIA grid without grid keyboard behavior. Tab → row → Enter opens it; Escape/Back returns to the originating item. Trap focus in modal dialogs only. Announce consequential updates once via live region, suppress noisy polling. Validate 200% zoom, reflow at 320 CSS px, visible focus, 4.5:1 normal text, 3:1 large text and essential UI boundaries. Compare visual screenshots and actual keyboard/assistive-tech use. [W3C contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [Target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
