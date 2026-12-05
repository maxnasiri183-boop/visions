# Decisions

This folder is the project's memory of *why*. Each file records one decision that the owner approved, rejected or replaced, with a link to the discussion that led to it. Read the index from top to bottom to learn how Visions got to where it is.

## How a decision is made

1. **Ask.** Open a GitHub issue labelled `decision` (or let an agent open it). It states the question, the options and what the agent recommends. All back-and-forth stays in that issue, in any language.
2. **Propose.** Copy [`template.md`](template.md) to `NNNN-short-title.md` with status `Proposed` and open a pull request. The PR links the issue.
3. **Decide.** The owner approves or rejects in the PR. Merging the PR with status `Accepted` (or `Rejected`) is the approval. The record names who decided and when.
4. **Apply.** Implementation PRs link the decision. If the decision changes a rule, the same PR updates `AGENTS.md` or the affected guide.
5. **Replace, never rewrite.** An accepted decision is not edited except for typos and links. To change it, write a new decision and set the old one to `Superseded by NNNN`.

Which changes need a decision record is defined in [0001](0001-ai-assisted-development-workflow.md#decision-levels).

## Index

| # | Decision | Status |
|---|---|---|
| [0001](0001-ai-assisted-development-workflow.md) | AI-assisted development workflow, documentation and quality gates | Proposed |

Decisions made before this folder existed are recorded in the [refactoring plan](../refactoring-plan.md#decisions) (approved 2026-11-28) and in Git history.
