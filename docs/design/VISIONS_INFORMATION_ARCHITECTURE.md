# Visions information architecture and page specifications

**D · Information architecture and F · Page-by-page redesign specification**  
Read alongside the [contract inventory](VISIONS_UI_UX_AUDIT.md) and [visual specification](VISIONS_DESIGN_SYSTEM.md). Reference numbers below correspond to the [approved image set](../../visions-final-design-references/design/references/README.md). Destinations are navigation labels. Existing public URLs remain valid. New destinations below require routing design during implementation; they do not imply an API exists.

## Navigation and route migration

| Current public entry or workspace | Disposition and destination | Reason |
|---|---|---|
| Operator `:8092/`, brand and top navigation | **Reorganize** into one right rail. Initially «افراد» when reviewed service is enabled. Preserve current camera landing on pilot-off deployments until a supported identity landing is enabled. Later make «صف بازبینی» the home for authorized reviewers. | Root, logo and first link currently perform three different jobs. No second «نمای کلی» is needed to open the same list. |
| `/?view=identified` | **Redesign** as «افراد» → «افراد شناسایی‌شده». | Existing reviewed-person aggregation is the honest first release. |
| `/?view=identified&person=…&appearance=…` | **Refine** as people list + optional inspector; «همهٔ حضورها» opens focused history. | Preserve saved evidence and stable appearance deep links. |
| `/?view=detections` including `source/status/after` | **Reorganize** under «دوربین‌ها ← تشخیص‌های چهره». | An investigator still needs every detection, including unknowns. |
| `/?view=live` and `/?view=recordings` with optional `source/occ/frame/face` | **Keep** both tasks, **merge navigation** under camera detail → «زنده» / «ضبط‌ها». | One viewer already owns both. Preserve timestamp, selected face, source fallback and direct diagnostic links. |
| `/?view=search` | **Refine** as «جست‌وجو ← جست‌وجو با تصویر». | Existing group results are useful; retain their evidentiary scope. |
| `/?view=gallery` including `q/status/after/person/version` | **Refine** separate «گالری مرجع»; versioned record and authorized enrollment remain inside it. | Enrollment is independent of whether a person was seen. |
| `/?view=health`; bell, access dialog, Ctrl/Cmd+K | **Reorganize** as «وضعیت سامانه», «دسترسی و ابزارها» and «یافتن» utilities. | Keep source feedback, bookmarks and shortcut without a phantom settings/profile account. |
| `:8091/`; `:8091/operations` | **Keep** Engineering Review and Pipeline Operations, English/LTR, with explicit engineering links. | Run/replay verification and operational troubleshooting have independent callers and write capabilities. |
| `:13000/d/visions-operator/operator-feed-and-search` and `/d/visions-pipeline/pipeline-operations` | **Keep** English Grafana. | Provisioned trends and diagnostics serve engineers. |
| Labeled `:18093/?view=identified`; synthetic gallery `:8094/?view=gallery` in scale profile | **Keep** isolated QA workspaces. | Preserve preview labeling, separate mounts/data and restricted synthetic API. No operator navigation into fixtures. |
| «صف بازبینی», «تاریخچهٔ حضورها», «دوربین‌ها» source list | **Missing but required**. Queue depends on review contracts. History initially can read reviewed pages. Camera summary can use existing source IDs. | Three distinct tasks with different units, scopes and permissions. |
| «نمای کلی», «گزارش‌ها», «تنظیمات» including provider setup | **Defer** standalone pages. | No supported portfolio metrics, role-scoped reporting or general settings/provider workflow. Preserve available status, session/access disclosure and gallery management in their actual homes. |

**Persistent navigation contract.** `source` identifies a feed, `occ` an airing, `frame` a frame index, `face` the exact detection. `person`, `appearance` and `version` identify different records. Preserve existing `originView/originSource/originOcc/originFrame/originFace` links. Extend the route codec and round-trip tests for stable, non-secret context only. Each history entry retains filter values, time anchor, sort, cursor/page, selected ID, focus key and scroll anchor. URLs contain only authorized, shareable record locators and query fields. Session-local history holds non-shareable state. Push on committed navigation or record change, replace transient edits. Back restores the referring row and focus, direct entry works without prior list state. Explicit links to unavailable records show an explanation and return action; never silently open the newest face.

## Desktop review wireframe

Read the three columns from right to left. The labels and values below illustrate the layout.

| Right navigation | Central list | Left inspector, only with selection |
|---|---|---|
| Visions | **افراد شناسایی‌شده** | **شواهد حضور** · بستن |
| افراد ● | دوربین: همه · بازه: ۲۴ ساعت گذشته | تصویر مرجع · نسخهٔ ۳ / چهرهٔ ثبت‌شده |
| دوربین‌ها | تصویر مرجع · نام یا شناسه · تعداد حضورها · آخرین دوربین · آخرین حضور | امتیاز شباهت ۰٫۷۸ · بازهٔ مدل ‎−1 … +1‎ |
| جست‌وجو | [چهره]  نمونهٔ الف · ۲ حضور · دوربین ب · ۱۰:۴۲:۱۸ | دوربین ب · ۱۰:۴۲:۱۸ · نمایش فریم اصلی |
| گالری مرجع | [چهره]  نمونهٔ ب · ۱ حضور · دوربین الف · ۰۹:۲۰:۳۱ | حضورهای اخیر · دوربین ب ۱۰:۴۲–۱۰:۴۳ · دوربین الف ۰۹:۱۰–۰۹:۱۱ |
| دسترسی و ابزارها | قبلی · بعدی | همهٔ حضورها · مشاهده ویدیو |

For the queue, replace the heading and status with «صف بازبینی» and «پیشنهاد سامانه». Review is attached to a specific closed appearance. A subject row can summarize several candidate appearances, but approving one cannot approve the others. Only a backend-established provisional group gets a stable anonymous group row. Raw unresolved observations remain accessible as detections. This preserves the decision unit even where references 00/01/02 mix statuses and display aggregate counts.

## Page specifications

Common to all Persian pages: one h1 and a labeled toolbar, scoped loading status, a distinct successful-empty result and a persistent retryable-error state. Retain last-good data with a dated stale indicator when safe. Clear protected bytes on access loss. Controls remain keyboard reachable, RTL text wraps and a focused row stays visible. On mobile preserve list state behind a single detail view with «بازگشت». See the [interaction and component rules](VISIONS_DESIGN_SYSTEM.md) for sizes, focus and motion.

### People and their inspector · Redesign · references 00, 02, 03

**Today.** `Identified` supplies a time/camera filter, reviewed list, inline evidence, visits and playback. The default pane split crowds identity rows and auto-selects the first visit. The list shows the winning reference and repeat rows represent visits only after selection.

**Design.** Show one row per `person` in the filter scope. Portrait then display name or ID, number of reviewed appearances, latest time and source. Label the count «حضور تأییدشده». Use the saved reference thumbnail as the initial list portrait, identify its source accessibly. An observed representative as the list portrait requires a bounded API thumbnail field. Omit redundant “approved” pills on a page where every row is reviewed. Expose camera/time first; offer text search or alternative cross-page sorts only when the API supports them. Portrait-neutral placeholder on missing image. Show «در این بازه حضوری تأیید نشده است» and «تغییر بازه» on a successful empty filter. A service failure offers retry. No empty inspector.

**Selection.** Open left inspector or full-width mobile detail. Place exact frozen reference crop and selected observed crop side by side with captions. Show version and «امتیاز شباهت», camera and Tehran time beside them. «نمایش فریم اصلی» expands the actual frame with one selected box. List three recent sessions with camera, start/end and «مشاهده ویدیو». Focus the requested older appearance even if outside the first three; label it separately. A recently published reference never replaces the saved reference. Missing reference, missing crop, expired original and denied access each have their own state. Preserve either image that remains available to the viewer. Keep one bounded player and no initial media fetch. [Reviewed components](../../operator/src/Identified.tsx) · [Handlers](../../identity/sighting_api.py)

### Review queue · Missing but required · references 00 and 01

**Task.** Decide whether one proposed appearance has sufficient evidence. The existing CLI lists closed candidates and withheld reasons. A read-only browser cannot act as that reviewer today. Queue list uses representative, candidate name/ID, number of pending appearances, last camera/time and review state. Scope controls include only supported filters. Row selection opens a compact inspector; arrows move within the current filter/snapshot. Closing it restores the row. No role/department/location labels without an authorized source.

**Decision.** Open one pending appearance, inspect the frozen reference, representative and original, then inspect its member evidence before deciding. Three recent session previews are a navigation aid, not the complete evidence required to approve a candidate. Allow approve, defer or reject only when the service records that specific transition, authenticated reviewer, reason where needed and version of evidence. Require an explicit decision, keep focus on the receipt, announce “remaining” only from authoritative counts. A concurrent change returns conflict and reloads that task. Empty means «موردی برای بازبینی در این محدوده نیست». Permission loss closes protected content. Keep separate states for ambiguous, unresolved and reviewed. Test keyboard-only and narrow-screen decision review. Dependency is an authorized, paginated candidate projection, membership and decision history, not a new skin on `/identified/people`. [Current CLI](../../identity/sightings.py)

### Full appearance history · Missing focused presentation · reference 03

**Task.** Investigate a person's returns across cameras. Reuse reviewed appearance list keyed by person/window/camera and frozen detail by appearance ID. Show the active filters, source and start–end per session. Use 20 per page when the bounded contract lands. Until then page the existing response honestly and label the available window. Explicitly distinguish total in the filter from rows in the current page. Separate returns across gaps or cameras. Open one appearance with one viewer, then restore the same page and scroll. Keep selected appearance visible when time advances; indicate new data with an explicit refresh. Retain a partial history on transient detail failure. On mobile sequence history → appearance → Back. Do not fetch every thumbnail or player in a long history. [Appearance list and detail](../../identity/sighting_api.py)

### Raw face detections · Reorganize · use 00 row grammar, secondary workflow

**Today.** A grid of up to 48 crops with stored model verdict, source, timestamp and a link to the exact moment. Useful for “did this camera detect anything?” Repeating crops are expected here. **Design.** Keep source/verdict filters and before cursor under camera investigation, include «تشخیص‌های جداگانه» in the heading. Use «تطبیق پیشنهادی», «ناشناخته», «کیفیت ناکافی», «در انتظار پردازش» or «خطای پردازش» as applicable. One concise caption per crop. A crop opens the retained occurrence/frame/face. An empty source/time/result set, delayed recognition, unavailable crop and offline service have different explanations. Use labeled links and lazy crops. On mobile a two-column or single-column grid depending on text fit. No browser clustering, synthetic ID or count of distinct people. [Detection browser](../../operator/src/Detections.tsx) · [Query and media](../../operator/server.py)

### Cameras, source detail, live and recordings · Reorganize / Keep · references 05 and 06

**List/detail.** Start with a read-only list of actual source IDs and operational state/time if returned by health. All sources from catalog/recordings are distinct from cameras with reviewed appearances. Camera click opens source context, then «افراد در این دوربین» applies the reviewed camera filter. «تشخیص‌ها», «ضبط‌ها» and «پخش زنده» open the existing views. Add human camera names, physical locations or provision/edit controls only after a permissioned registry exists. No invented camera photographs, geographic hierarchy, person counts or uptime. Loading state can show IDs first and fetch health on demand. Inactive/unknown health is different from confirmed outage. Mobile detail is one column. Avoid a live request for every listed source.

**Live.** Keep `VideoPage`, speed where supported, synchronized `FaceOverlay`, `Timeline`, pause/select and face inspector. Live uses retained segments and can lag the camera. Show «پخش زنده» with freshness and source. Plain text for disconnected/storage/processing state. Freeze the clicked moment. A keyboard-selectable alternative identifies each face on that frame. Details and credentials stay out of the main layout. No decorative scanning.

**Archive.** Keep the occurrence list, selection, playback speed, frame navigation, timeline and exact face deep links. Use source and wall time for the list, LTR media elapsed time for playback. Repeated airings have separate occurrence IDs. Distinguish loading segment, gap in detection evidence, failed decode and expired footage. Mobile presents player → timeline → one expandable evidence panel, and preserves Back. Existing timeline, playback callbacks, injector and inspector own media interaction. [Video](../../operator/src/Video.tsx) · [Timeline](../../operator/src/Timeline.tsx) · [Boxes](../../operator/src/FaceOverlay.tsx) · [Source and recording API](../../operator/server.py)

### Image search and quick find · Refine · reference 04

**Image search.** Existing split upload + results layout leaves a large empty panel and loses local state when navigating out. Start with «انتخاب تصویر», face selection if more than one, source and clearly zoned time range, then «جست‌وجو». Collapse the upload form to a small query summary after a successful search. Present one representative per returned candidate appearance, ranked by similarity; disclose member observations on request. Label any client-side resort «در میان این نتایج». An explicitly scoped unique-reviewed-person search would require new server grouping/ranking. No person count for raw groups. Save bounded, session-local search context with expiry. Distinguish invalid/oversize image, no usable face, no results under filters, expired probe and service failure. Let the operator replace a probe explicitly. Native file input, keyboard face choice, text labels and a cancelable/retryable submit. Mobile stacks query above results. Keep sample probes distinguishable from operator data. [Search](../../operator/src/Search.tsx) · [Backend](../../identity/search.py)

**Quick find.** Keep the keyboard shortcut and native modal. Label the sections «گالری مرجع», recent recordings and exact detection ID as applicable. State limited scope. No-result text is scoped to the queried source. On selection restore focus or route to a stable record. Do not suggest semantic text search, organizational directory or a global archive index. [Shell](../../operator/src/Shell.tsx)

### Gallery, versioned person and enrollment · Refine · derived from 02/03

No dedicated gallery reference was supplied. Keep portrait browsing, prefix search, status/version filters, cursor navigation, individual reference crops, draft versus published version, reference-linked examples and return-to-origin. Present a bounded grid of natural face crops, name and reference count. In detail, label «تصویر مرجع» and «نمونه‌های تطبیق ثبت‌شده» separately. Keep version selector when moving into a person. Link approved history only when the correct reviewed person can be resolved. Long filenames/IDs use bidi isolation and an accessible full value. Distinguish version absent, person absent in that version, rejected reference, empty draft and backend failure. The read-only scale UI shares presentation without administration. Keep 24 per page, existing lazy images and scroll restoration.

Move «مدیریت گالری» into the gallery's secondary actions, preserving the actual key-gated management flow. Authorized staff upload a reference, see its eligibility and explicitly publish. On 403 explain that management access is required; keep draft and published versions visible where permitted. A permanent role-driven button requires a real authorized capability response. Keep the key in memory only. Do not display original enrollment uploads. [Gallery](../../operator/src/Gallery.tsx) · [Reference examples](../../operator/src/ReferenceAppearances.tsx) · [API](../../identity/api.py)

### Status, notifications and session tools · Reorganize · utility treatment from 00/08

Today Health combines source receipt, freshness, queue/backlog, worker state, retention/recovery and soak. Bring source, last received time and current state forward; disclose engineering metrics and links under «جزئیات فنی». Keep dated last-good state while polling. Differentiate no configured source, no traffic and unavailable telemetry. Announce a change of state once; avoid announcing every refresh. Mobile uses stacked source rows. Bell opens actionable source notices with time and a source link. Access dialog explains the private tunnel and gallery privileges; no invented user name, profile editor or admin policies. Hide operational pollers when their view closes. [Health](../../operator/src/Health.tsx) · [Dialogs](../../operator/src/Shell.tsx)

### Engineering Review, Operations and Grafana · Keep · independent visual contracts

**Review, `:8091/`.** Existing run picker, sample video, frame selection, crop/hash, Kafka/SQL evidence, new-run and replay verification are engineering workflows. Retain current English/LTR layout and actions, distinct from a Persian review decision. Keep direct links and accessible frame/face controls. Preserve pending job, empty manifest and replay failure states. No need to embed this player in the operator shell. [Review UI](../../web/static/index.html) · [Verification procedure](../review.md)

**Operations, `:8091/operations`.** Current English feed state, performance, stage diagnostics, ingestion and resource tables refresh periodically. Keep the independent snapshot endpoint and links to Review and Grafana. Preserve stale/disconnected, no traffic and unknown metric states. Keep tables and keyboard navigation usable at narrow widths. [Operations UI](../../web/static/operations.html) · [Snapshot](../../web/operations.py)

**Grafana.** Keep both provisioned dashboards as separate trend/diagnostic surfaces, Grafana's own navigation and English timestamps/legends. Verify linked UIDs, time ranges, no-data and datasource error behavior after shell changes. No operator token overrides or embedded auto-refresh iframes. [Dashboard definitions](../../monitoring/grafana/dashboards)

**Labeled preview and scale gallery.** Preserve the QA fixture label, independent URLs, gallery-only route override for scale and server read allow-list. Empty/partial data is a legitimate fixture state. Re-run identical workflows with synthetic IDs and bounded tile requests. Use no production person/portrait as test data. [Scale Compose](../../compose.gallery-scale.yaml) · [Fixture routing](../../operator/src/main.tsx)

### Reference-only destinations

Reference 07 shows a trend chart and ranked people/cameras. Shipping that screen needs agreed counting units, coverage/time zones, server aggregation and export/read permissions. Reference 08 depicts account preferences and an external VMS integration; neither provider credentials nor account/alert settings have a verified operator API. Keep both absent from the initial rail. A dedicated overview has no approved screen or distinct job yet. The daily landing and scoped utility controls cover the supported work.
