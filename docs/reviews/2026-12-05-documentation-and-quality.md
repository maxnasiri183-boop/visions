# Documentation and quality review, 2026-12-05

Report · Snapshot · Verified 2026-12-05 at `4b77115`. Not updated after this date; the follow-up is [decision 002](../fa/decisions/002-ai-development-workflow.md).

Scope: every Markdown file, the `Makefile`, packaging, tests and Git history, read against the goals of a commercial, scalable product developed mainly by AI agents under one owner.

## What is already good

- **A real engineering standard.** `AGENTS.md` states principles (deep modules, one owner per state, stable persisted formats) and a domain vocabulary (source, occurrence, frame, detection, observation, decision, appearance) that the code follows.
- **One entry point.** The `Makefile` builds, tests, releases, deploys, checks and rolls back; `infra/t4/versions.env` makes Git history the deployment history; images carry their revision label.
- **Evidence culture.** Guides cite measurements, fixed fixtures and verification commands rather than claims. The refactoring plan has a decision table, phases with acceptance criteria and an incident write-up.
- **Clear ownership map.** [`packaging.md`](../packaging.md) maps every runnable to its source, build and deployment unit.
- **Commit messages explain intent.** Most read as a sentence about the behaviour that changed.

## Findings

| # | Severity | Finding | Evidence | Proposed fix |
|---|---|---|---|---|
| 1 | High | Decisions and approvals are not traceable | The last 35 commits on `main` (first-parent) were pushed directly; PRs stopped after #31. The reasoning lives in chat sessions. | Decisions discussed in issues and recorded in the repository; local and CI gates on a single branch (002 §2–4) |
| 2 | High | No automated quality gate | No CI workflow, no lint or format configuration, 3 Java test classes, no frontend tests; Python checks are scripts that print `PASS`; `make test` needs the T4's deployed images | CI with the host-independent targets, `ruff`, navigation unit tests, visual regression (002 §4) |
| 3 | High | Design documents point at a layout that no longer exists | 165 broken relative links in `docs/design/` (`../../operator/src/…`, `../../identity/…`, `../../web/static/…`, `compose.*.yaml`); the approved reference images in `visions-final-design-references/` are not in the repository | Re-point links to `apps/operator/…`; add the references or record where they live; mark the audit as a dated snapshot |
| 4 | Medium | Guides describe removed components | `operator.md` lists a "CPU reference Review" and the A100 deployment as current; `review.md` is titled "file-feed"; `workspace-validation.md` describes Operations and links a missing `benchmark.md`; `deploy.md` still says legacy root Compose files exist until Phase 3; the design IA keeps `:8091/operations` | Split each into a current guide and a dated report; remove or banner the history |
| 5 | Medium | Plan status is out of date | `refactoring-plan.md` progress ends at Phase 2, while commits `10588ff`, `26ec8c9`, `62c02a1`, `16b66be` and `cd2ef28` delivered Phase 3 items | Record Phase 3 status and deviations; move current priorities to `docs/roadmap.md` |
| 6 | Medium | Documents have no kind or status | Living guides, pilot reports and proposals sit side by side in `docs/` with no marker of which ones are current | One status line per document, checked by `make check-docs` |
| 7 | Medium | No authentication, roles or audit in the operator product | Access is the SSH tunnel; gallery editing uses a shared key in `private/operator/.gallery-admin`; the design backlog (item 10) already lists reviewer identity and audit as a prerequisite | L2 decision on identity, roles and audit before any customer deployment |
| 8 | Medium | Commercial and legal prerequisites are not recorded | Face recognition processes biometric data; recognition and detection models, and research datasets (VidTIMIT, Glint360K non-commercial terms), have their own licences | L2 decision: privacy and data-retention policy, model and dataset licence review for commercial use |
| 9 | Low | Two distributions install the same top-level package | `visions-operator` and `visions-identity-research` both ship `identity`; installing both merges files into one directory | Rename the research package (for example `identity_research`) while keeping its public launchers |
| 10 | Low | Host address and user appear in guides | `operator.md` and `review.md` contain the server IP and SSH user | Move to `private/` or a placeholder before the repository is shared with contractors |
| 11 | Low | `refactoring-plan.md` says `versions.env` names every image by SHA | Third-party images are pinned by tag | Pin by digest, or correct the sentence |

## Scalability, as found

The design scales by site: one T4 host runs recording, GPU detection, Kafka, StarRocks, MinIO and the operator. Kafka and StarRocks scale beyond one host; the feed and identity state is SQLite on the host, and recognition runs SFace on CPU with four threads. The A100 pilot showed recognition as the first bottleneck (2,427 observations waiting at eight sources). Exact gallery search over 128-dimensional vectors stays small in memory up to hundreds of thousands of people (see [large-gallery-data.md](../large-gallery-data.md)). None of this needs to change before written commercial targets show that it must; the targets themselves are missing.
