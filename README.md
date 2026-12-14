# skills

[![skills.sh](https://skills.sh/b/SystemFiles/skills)](https://skills.sh/SystemFiles/skills)

Agent skills I've built or augmented from other sources, packaged as a [skills.sh](https://www.skills.sh/) source you can install from with the [`skills` CLI](https://github.com/vercel-labs/skills).

Each skill is a directory under `skills/<name>/` containing a `SKILL.md` (plus any helper scripts/evals). The `skills` CLI installs them into whichever AI coding agents you have (Cursor, Codex, Claude Code, and [many more](https://github.com/vercel-labs/skills#supported-agents)).

## Available skills

### Authored here

| Skill | Description |
| --- | --- |
| `issue-triage` | Turn a rough GitHub Issue into an agent-executable sealed body with `ready` + size labels (explicit invocation). Clarifying Q&A persists under `.issue-triage/` (gitignored) for resume. Ships `issue_ops` + validators, offline `evals/`, and `mock_gh` for script unit tests. |
| `github-pr` | Create, update, view, comment on, or merge GitHub PRs and issues with jj + `gh`. Preflight script handles fork → upstream heads, existing-PR detection, and repo or owner-default templates. |
| `eli5-concrete` | Explain a topic like I'm five as an HTML page of big pictures, each grounded by the real code, config or error it stands for, as before → after deltas. Pages follow the reader's light or dark theme. Ships a page template. Builds on upstream `eli5`. |
| `bro` | Slash-command only (`/bro`): restate the last message plainly and concisely, without jargon. |
| `handoff` | Slash-command only (`/handoff`): compact the conversation into a handoff doc under `~/.handoffs/<repo>/`, numbered per topic and shared by every worktree of the repo, and print its absolute path. Adapted from mattpocock/skills `handoff`. |
| `jj-case-insensitive-clone-fix` | Diagnose and fix the `jj git clone` "Failed to update refs" error on case-insensitive filesystems (e.g. macOS APFS). |
| `jj-worktree` | Isolated jj workspace per repo in scope, via `jj workspace` rather than git worktree. Use when asked to work in a worktree, or via `/jj-worktree`. |
| `jj-worktree-cleanup` | Remove workspaces recorded by `jj-worktree` after the user confirms; work not yet pushed to a remote needs an explicit OK. Use when asked to delete those worktrees, or via `/jj-worktree-cleanup`. |
| `lavish-safe` | Local-only Lavish HTML review via `lavish-axi`, with share and telemetry forbidden. |
| `polish` | Get an open GitLab MR or GitHub PR merge-ready: rebase, simplify and de-slop, check repo standards, check each review comment against the code before fixing, declining or escalating it, reply and resolve, fix CI and update the description, with each step in its own commit. Ships `review_threads.py` to list, reply to and resolve threads on either forge. |
| `pr-feedback-qa` | Disposition PR or file-based review feedback one item at a time (Address / Skip / GitHub Issue), with resumable JSON sessions under `.scratch/pr-feedback-qa/` and a final decision table. |
| `resume` | Slash-command only (`/resume`): continue from the newest `handoff` doc for the current repo (or a named topic or path), checking which MRs and workspaces changed since. Needs `handoff` installed alongside. |
| `research_codebase` | Map how a codebase works today and save a dated, citation-backed report under `thoughts/`, using parallel sub-agents by default. |
| `sdd-qa` | Ask SDD `docs/specs` clarification questions ONE-by-ONE and write decisions back to the questions file (explicit slash invocation). |
| `sykesdev-design-system` | Apply the sykesdev Harbor Chart design system to app UI, pages, and fully self-contained single-file HTML documents. Ships tokens, a component + behavior layer, self-hosted fonts, the mark, a document starter, `bundle_html.py` (inline everything into one sendable file) and `render_check.py` (tmp screenshots for judging, not shipping). |
| `sync-upstream` | Sync a fork's default branch with its upstream remote using merge or rebase, resolving conflicts as needed. |
| `useful-mr-descriptions` | Write PR/MR descriptions as a TLDR blockquote, then Why, then What changed; honors repo templates and cuts what CI already shows. |
| `visual-explain` | Interactive local HTML explanation of a diff/branch/PR (Background, Intuition, Code walkthrough, Quiz). Adapted from sighup/claude-workflow `cw-explain`. |
| `write-adr` | Record, draft, supersede, or review an architecture decision record under `docs/adr/`. |
| `write-better` | Plain, jargon-free writing for anything a human reads: PRs, issues, tickets. |
| `zed` | Open the active jj workspace (not the root checkout) in the Zed IDE. |

### Vendored from upstream

These skills are copied verbatim from their upstream repositories and kept fresh
automatically, so they install from this one source alongside the authored
skills. They are declared in [`upstream-skills.toml`](upstream-skills.toml),
copied in by `scripts/sync_upstream_skills.py`, and refreshed on a schedule by
the [Sync Upstream Skills](.github/workflows/sync-upstream-skills.yml) workflow.
Do not hand-edit `skills/<name>/` for these; change the catalog instead.
Provenance (source commit and license) is recorded in `upstream-skills.lock.json`.

| Skill | Upstream | License | Description |
| --- | --- | --- | --- |
| `clean-code` | [sickn33/agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills) | MIT / CC-BY-4.0 | Apply "Clean Code" (Robert C. Martin) principles to turn working code into clean code. |
| `code-review` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Two-axis review (Standards + Spec) of changes since a commit, branch, tag, or merge-base. |
| `documentation` | [anthropics/knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) | Apache-2.0 | Write and maintain technical docs: READMEs, API docs, architecture docs, runbooks. |
| `codebase-design` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Shared vocabulary for designing deep modules (interfaces, seams, testability). |
| `domain-modeling` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Build and sharpen a project's domain model (`CONTEXT.md` / ADRs). |
| `grill-me` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Relentless interview to sharpen a plan or design (explicit invocation). |
| `grill-with-docs` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Same grilling loop, also producing ADRs and glossary docs as you go. |
| `grilling` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Stress-test a plan/decision/idea with a decision-tree interview. |
| `improve-codebase-architecture` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Scan for deepening opportunities, present an HTML report, then grill one. |
| `prototype` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Throwaway logic or UI prototype to answer a design question. |
| `research` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Investigate a question against primary sources and write findings as Markdown in the repo. |
| `sdd` | [liatrio-labs/spec-driven-workflow](https://github.com/liatrio-labs/spec-driven-workflow) | Apache-2.0 | Spec-driven development: spec → task list → implementation → validation, with proof artifacts. |
| `tdd` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Test-first / red-green-refactor workflow with seam-based tests. |
| `teach` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Teach a skill or concept inside the current workspace. |
| `terraform-style-guide` | [hashicorp/agent-skills](https://github.com/hashicorp/agent-skills) | MPL-2.0 | Write and review Terraform HCL using HashiCorp's style conventions. |
| `to-spec` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Synthesize the current conversation into a spec and publish it (explicit invocation). |
| `to-tickets` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Break a plan, spec, or conversation into tracer-bullet tickets with blocking edges (explicit invocation). |
| `wayfinder` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | Map large work as decision tickets on an issue tracker and resolve them one by one. |

## Install

Prefer [`bun`](https://bun.sh) / `bunx` over `npm` / `npx`.

List the available skills without installing:

```bash
bunx skills add SystemFiles/skills --list
```

Install a single skill (interactive agent selection):

```bash
bunx skills add SystemFiles/skills --skill issue-triage
```

Install to specific agents (e.g. Cursor and Codex):

```bash
bunx skills add SystemFiles/skills --skill issue-triage -a cursor -a codex
```

Install non-interactively (CI-friendly):

```bash
bunx skills add SystemFiles/skills --skill issue-triage --yes
```

Install globally (available across all projects) instead of into the current project:

```bash
bunx skills add SystemFiles/skills --skill issue-triage --global
```

Install every skill in this repo:

```bash
bunx skills add SystemFiles/skills --skill '*'
```

Laptop `--global` writes into your home skill dirs. Cursor Cloud Agents run on isolated VMs and do not see that home.

### Cursor Cloud

Cloud Agents load skills from the consumer checkout (`.cursor/skills/` or `.agents/skills/`) and from skill dirs on the **VM** home. They do not load a workspace-root plugin manifest.

Preferred: attach a Cloud environment whose `install` runs at Build time:

```bash
bunx skills add SystemFiles/skills --skill '*' --yes --global
```

That populates the VM home skill dirs. Re-run a Build after catalog changes. A just-in-time agent with no environment skips this and gets only what is already in the checkout.

Fallback: install (or copy) selected skills into the consumer repo and commit:

```bash
bunx skills add SystemFiles/skills --skill issue-triage --yes
```

Then commit the resulting `.cursor/skills/` or `.agents/skills/` paths.

## Updating and removing

```bash
# Update installed skills from this source
bunx skills update

# Remove a skill
bunx skills remove issue-triage
```

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for how to add or update a skill, run validation (`task validate`), and the commit/PR conventions.
