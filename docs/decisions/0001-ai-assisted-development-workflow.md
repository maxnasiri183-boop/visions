# 0001 · Develop Visions with AI agents through reviewed pull requests, recorded decisions and automated gates

- **Status:** Proposed
- **Level:** L2 (owner approval)
- **Discussion:** this pull request (the first decision has no earlier issue)
- **Proposed by:** Claude Code session · 2026-12-05
- **Decided by:** —

## Context

Visions is meant to become a commercial, scalable product built mostly by AI agents, with one owner who guarantees quality in code and design without losing track of the project. The [documentation and quality review of 2026-12-05](../reviews/2026-12-05-documentation-and-quality.md) found:

- **Strong engineering content, but drift.** Guides are precise and measurement-backed, yet 166 relative links are broken (165 of them in `docs/design/`), several guides still describe the A100 host, the removed planner, Operations or legacy Compose files, and the refactoring plan's progress stops at Phase 2 although Phase 3 work has shipped.
- **No record of approvals.** The last 35 commits on `main` were pushed directly, without a pull request. The reasoning and the owner's approval for them exist only in chat sessions that a new person cannot read.
- **Gates depend on memory.** There is no CI, no linter or formatter configuration, few unit tests (3 Java test classes, no frontend tests), and `make test` needs the deployed images on the T4 host. Rules in `AGENTS.md` are followed only when an agent remembers them.
- **No visual baseline for design.** The design system exists as prose; the approved reference images it cites are not in the repository, and UI changes are not compared against screenshots automatically.

Industry evidence points the same way. The 2025 DORA report finds that AI amplifies a team's existing strengths and weaknesses: teams with loosely coupled systems, fast feedback, mature version control and disciplined review gain, others do not. Google approves a change when it improves overall code health and keeps changes small. Oxide, Rust, Go and Kubernetes route significant decisions through written proposals discussed in pull requests; AWS and Google Cloud recommend Architecture Decision Records kept beside the code. Anthropic's guidance for Claude Code is to keep agent instructions short, give the agent a check it can run, enforce rules without exceptions with hooks and CI rather than prose, and have a reviewer who did not write the code. Sources are listed at the end.

## Options

| Option | Benefits | Costs and risks |
|---|---|---|
| A. Keep working in chat sessions and push to `main` | Fastest for one person | Decisions and approvals are invisible; drift grows with every agent; nobody can join |
| B. Heavyweight process (separate wiki, tickets for everything, mandatory specs) | Complete records | Slow; documents leave the repository and rot; agents cannot read them |
| **C. Repository as the single source of truth: issues for discussion, decision records for outcomes, pull requests for every change, gates in CI** | Every decision is traceable from code to conversation; agents and humans read the same files; quality is enforced by machines first | Small overhead per change; needs a CI runner and a one-time cleanup |

## Decision

Option C, with the rules below. Merging this record adds them to `AGENTS.md`.

### 1. Where things live

| Kind | Place | Rule |
|---|---|---|
| Conversation | GitHub issue (one per question or feature) and PR comments | Any language. Agents read and write them with `gh`. Chat sessions are scratch space: anything decided there is copied into an issue or a record. |
| Decision | `docs/decisions/NNNN-*.md` | Immutable once accepted; replaced by a new record. |
| Current truth | `README.md`, `AGENTS.md`, guides in `docs/` | Must match `main`. Updated in the same PR as the code they describe. |
| Snapshot | `docs/reviews/`, validation and pilot reports | Dated, never updated except for a banner that points to the current guide. |
| Plan | `docs/roadmap.md` (to be created) | Current priorities, open decisions and who is waiting on whom. The first page a newcomer reads after the README. |

Every document starts with one line: `Kind · Status · Last verified <date> at <commit>`.

### Decision levels

| Level | When | What the agent does |
|---|---|---|
| L0 | Within existing rules and easy to revert: bug fix, refactor with equal behaviour, test, docs fix | Opens a PR; merges after checks and an independent agent review pass |
| L1 | Visible behaviour or design change inside an approved plan | Opens a PR with evidence; the owner reviews and merges |
| L2 | Persisted data, schemas, events or URLs; a new service, dependency, model or dataset; security, privacy, authentication or licensing; operator workflow or visual direction; anything irreversible or that costs money; scale targets | Opens a `decision` issue with options and a recommendation, then a `Proposed` record. No implementation is merged before the record is `Accepted`. |

When in doubt, the higher level applies.

### 2. How every change is made

1. Work on a branch; every change reaches `main` through a pull request. No direct pushes to `main`, including deploy commits that only change `infra/t4/versions.env`.
2. One purpose per PR, small enough to review in one sitting. Non-trivial work starts from an issue with acceptance criteria.
3. The PR description follows [the template](../../.github/pull_request_template.md): why, what changed, the decision it implements, the evidence (commands and their output; for UI, screenshots before and after at 1440 px and 390 px), and the documents updated.
4. A reviewer that did not write the change (a fresh agent session or `/code-review`) reviews the diff against the issue or decision and reports correctness problems, not style preferences.
5. The fixed-clip baseline in `AGENTS.md` stays the acceptance oracle for anything that touches detection, Kafka, SQL or recognition.

### 3. Gates enforced by machines, not memory

Introduced in this order, each in its own PR:

1. `make check-docs`: relative links resolve, every document has its status line, the decision index lists every record.
2. CI on every pull request running `make test` targets that do not need the T4 (frontend typecheck and build, deploy-model rendering, build contexts, feed and operator checks on CPU images), plus `check-docs`.
3. Formatting and lint: `ruff` for Python, the existing `tsc --strict` for TypeScript, Gradle checks for Java. A Claude Code hook formats edited files.
4. Frontend unit tests for the URL and navigation contract (`navigation.ts`), which carries the operator's deep links.
5. Visual regression: Playwright screenshots of the operator views at fixed viewports on the isolated fixture, plus an automated accessibility scan, compared on every UI PR.
6. Branch protection on `main`: pull request and passing checks required.

### 4. Quality rules for design

- `docs/design/VISIONS_DESIGN_SYSTEM.md` is the authority for tokens, type and layout; approved reference images move into the repository (or a recorded private location) so the links work.
- A UI change is reviewed from screenshots and the visual diff, not from code alone. Changing the visual direction is L2.

### 5. Architecture and scale

- Keep the current shape: one host per site, one Compose file per unit, deep modules, no abstraction without a second implementation. Simplicity and the principles already in `AGENTS.md` stay in force.
- Scale is driven by written targets, not by anticipation. The next L2 decision records the commercial targets (cameras per site, gallery size, time to searchable, sites per customer); architecture changes follow the first measured target that the current design cannot meet.

## Consequences

- The owner reviews pull requests and decision records instead of chat transcripts, and can stop at L2 points only.
- A newcomer reads `README.md`, `docs/roadmap.md` and the decision index, then follows links into issues to see the full discussion.
- Agents spend a little more effort per change on descriptions and evidence; in return a fresh session starts from accurate documents.
- Follow-up PRs after acceptance: update `AGENTS.md`; fix the documentation drift listed in the review; add `check-docs`; set up CI; add `docs/roadmap.md`; open the scale-targets and commercial-readiness decisions.

## Verification

Revisit after one month: every commit on `main` arrives through a PR; `check-docs` passes; each L2 change has a record linked from its PR; a person who did not work on the project can explain the last five decisions from the repository alone.

## Open questions for the owner

1. Language of decision records and guides: English (current convention, readable by any contractor) with Persian discussion in issues, or Persian records?
2. CI runner: GitHub-hosted runners for everything that needs no GPU, with T4-only tests run on the host before deployment?
3. Which agent reviews: the same tool in a fresh session, or a second tool, to keep reviews independent?

## Sources

- [DORA 2025: State of AI-assisted Software Development](https://dora.dev/dora-report-2025/) and [Google's summary](https://blog.google/technology/developers/dora-report-2025/)
- [Google engineering practices: the standard of code review](https://google.github.io/eng-practices/review/reviewer/standard.html)
- [Oxide RFD 1: Requests for Discussion](https://rfd.shared.oxide.computer/rfd/0001)
- [AWS Prescriptive Guidance: ADR process](https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html) · [Google Cloud: architecture decision records](https://docs.cloud.google.com/architecture/architecture-decision-records)
- [Claude Code best practices](https://code.claude.com/docs/en/best-practices) · [AGENTS.md and the Agentic AI Foundation](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation)
- [GitHub Spec Kit: spec-driven development](https://github.blog/ai-and-ml/generative-ai/spec-driven-development-with-ai-get-started-with-a-new-open-source-toolkit/)
