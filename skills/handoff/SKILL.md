---
name: handoff
description: >-
  Compact the current conversation into a handoff document so a fresh agent
  session can pick up the work, saved per repo under ~/.handoffs and numbered
  per topic. Use when the user invokes /handoff. Pair with /resume to continue
  from it.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

# Handoff

Write a handoff document so a fresh agent can continue the work without this
conversation. The next session starts with `/resume`, which finds the newest
handoff for the repo on its own.

## 1. Pick the path

Choose a short topic slug for the workstream (`provisioner-descriptor`,
`auth-fix`). Reuse the slug of the handoff this session resumed from, if any,
so the chain stays numbered. Then run, from the repo working tree:

```bash
python3 <path-to-this-skill>/scripts/handoff_path.py new <topic>
```

It prints the next free absolute path, such as
`/Users/me/.handoffs/mte-core/handoff-provisioner-descriptor-4.md`. Every jj
workspace and git worktree of a repo shares one folder. Outside a repo it
uses the current directory's name. `HANDOFF_HOME` overrides `~/.handoffs`.

## 2. Write it

Write for an agent that has never seen this conversation. Reference other
artifacts (specs, plans, ADRs, issues, MRs, commits, diffs) by path or URL
instead of copying them. Use these sections, and drop any that would be
empty:

- **Goal**: what the workstream is for, in one or two sentences.
- **Session transcript**: an `@`-reference to the current session's chat
  transcript (`@<absolute-path>`), so the next agent can inspect full history
  if needed. Find it with:

  ```bash
  python3 <path-to-this-skill>/scripts/handoff_path.py transcript [--dir <agent-transcripts-dir>]
  ```

  Pass `--dir` if your runtime context gives the `agent-transcripts` folder
  path directly; otherwise omit it to auto-detect for this repo/workspace.
- **Tickets**: each Jira, GitHub, or GitLab ticket/issue in scope — key or
  number, title, URL, current status, and what is left on it.
- **Where things stand**: what is done, what is in progress, what is
  verified and how.
- **Next action**: the single next thing to do. If the user passed
  arguments, they describe the next session's focus; tailor this to it.
- **Open MRs/PRs**: one line each with number, URL, target branch, state
  (draft, open, merged, closed) and what is left on it. Note stacking.
- **Workspaces**: repo, workspace path, change ID and bookmark for each one
  in use.
- **Artifacts**: absolute paths or URLs of plans, diagrams, checklists,
  specs and reports the next session should keep current.
- **Decisions**: what was decided and why, one line each, so the next
  session does not reopen them.
- **Gotchas and fixes**: issues hit during this session and how each was
  fixed (symptom → root cause → fix/workaround), so the next agent knows
  ahead of time and can apply the same fix if it hits them again.
- **Open questions**: anything the next session should ask the user or
  resolve before proceeding.
- **Suggested skills**: which skills the next agent should load.

Redact secrets, tokens, passwords and personal data.

## 3. Report the path

End your reply with the absolute path on its own line. Never shorten it to
`$TMPDIR`, `~` or a bare file name; the user pastes it into the next session.
