---
name: resume
description: >-
  Continue work from the newest handoff document for the current repo, written
  by /handoff. Use when the user invokes /resume, optionally with a topic, a
  handoff path, or instructions for this session.
argument-hint: "[topic | path] [what to do in this session]"
disable-model-invocation: true
compatibility: Requires the handoff skill installed next to this one (it ships the path helper).
---

# Resume

Pick up a workstream from a handoff written by `/handoff`. The handoff is a
snapshot; the repo, MRs and environments may have moved since.

## 1. Find the handoff

- If the user gave a path, use it.
- Otherwise run this from the repo working tree, with the topic if the user
  named one:

  ```bash
  python3 <path-to-this-skill>/../handoff/scripts/handoff_path.py latest [topic]
  ```

  It prints the newest handoff for this repo. All worktrees of a repo share
  one folder, so this works from the main checkout or any worktree.
- If no topic was given, also run `handoff_path.py list` and look at the
  newest few. When they span several topics, say which one you picked and
  name the others, so the user can redirect you.
- If nothing is found, say so and ask for a path. Handoffs written before
  this skill existed may be in `$TMPDIR` (`ls -t "$TMPDIR"/handoff-*.md`).

## 2. Read and load

Read the whole handoff. Load the skills it suggests. Open the artifacts it
lists (plans, checklists, specs) before acting on them.

## 3. Check what changed since

Before doing anything, refresh what the handoff claims:

- Fetch (`jj git fetch --all-remotes`) and check each listed MR/PR's state
  and target branch. Things the user merged or closed since are the most
  common change.
- Check the listed workspaces still exist and which change each one has
  checked out.
- Fold in anything the user said in this message ("I merged !560").

## 4. Report, then continue

Tell the user, briefly:

- the absolute path of the handoff you resumed
- what changed since it was written
- the next action you are about to take

Then take it. If the user gave instructions, they override the handoff's
next action. Ask first only when the instructions conflict with the handoff
or the next action is unclear.

When this session ends with `/handoff`, reuse the same topic so the chain
stays numbered.
