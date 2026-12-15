---
name: polish
description: >-
  Get an open GitLab MR or GitHub PR ready to merge: rebase and fix
  conflicts, simplify and de-slop the diff, check it against repo standards,
  check each review comment (human or AI) against the code and then fix,
  decline or escalate it, reply and resolve, fix CI, and update the
  description, with each step in its own commit. Use when the user invokes
  /polish, or asks to polish, clean up, finish, or address feedback on an MR
  or PR, or a stack of them.
argument-hint: "[MR/PR URL or number, or several for a stack]"
compatibility: >-
  Requires jj, plus glab (GitLab) or gh (GitHub), authenticated. Uses the
  useful-mr-descriptions and write-better skills when installed.
---

# Polish

Take an MR/PR from "works" to "ready to merge" without changing what it is
for. You act on your own and ask only when a change would alter the design
or you can't tell whether a comment is right.

## Ground rules

- **Check every claim in code before acting on it.** Review comments, AI
  findings and your own suspicions are claims, not facts. Read the code,
  run the test or reproduce the case. If you can't confirm a claim, don't
  fix it; say so in the reply.
- **Keep it simple.** Don't add code for rare edge cases. Don't add code
  that will be dead later unless a stacked MR removes it. "Re-run the
  pipeline" is an acceptable answer to a rare race.
- **Don't change scope.** Only behavior changes that review feedback asks
  for and you confirmed. Anything that would change the design goes to the
  user first.
- **One step, one commit.** Each step below that changes files gets its own
  new commit on top. Never squash fixes into the MR's existing commits.
- **Never approve, merge, or close** the MR unless the user asked.
- **Main checkout dirty?** Work in a `jj-worktree` on the MR's bookmark.

## 0. Find the MR

From the argument, or the bookmark nearest `@`. For a stack, polish from the
bottom up and rebase each child onto its polished parent before you start
on it.

## 1. Sync

Fetch, rebase onto the target branch, resolve conflicts, and run the repo's
tests. A conflict resolution is part of the rebase, so it isn't a separate
commit.

## 2. Simplify and de-slop

Review the MR's full diff against its target and fix:

- dead code, unused parameters, leftover debug output
- duplicate logic that already exists elsewhere in the repo
- abstraction, configuration or error handling the change doesn't need
- defensive code for cases that can't happen or are rare enough to ignore
- comments that narrate the code, restate the change, or speak to the
  reviewer
- style that doesn't match the surrounding code

Commit: `refactor: simplify <area>` (or the repo's convention).

## 3. Repo standards

Read the repo's `AGENTS.md`, `CONTRIBUTING.md` and any coding-standards
skill or doc they point to. Check the diff against them: tests for new
behavior, changelog entries, docs for every renamed or removed flag, env var,
field or path. Commit what you fix.

## 4. Review feedback

List the open threads with the bundled script, run from the repo:

```bash
python3 <path-to-this-skill>/scripts/review_threads.py list <MR-or-PR>
```

It prints JSON: `id`, `author`, `path`, `line`, `body`, `replies`, `url`. Add
`--all` to also see resolved threads and general comments, where AI reviewers
usually post their overall verdict. Pass the URL when the MR isn't on the
`origin` remote (for example a PR from a fork to its upstream).

For each thread, check the claim in code, then pick one:

| Decision | When | Then |
| --- | --- | --- |
| Fix | Confirmed, and the fix doesn't change the design | Fix it |
| Decline | Not confirmed, rare edge case, out of scope, or already handled | Reply with the reason in one or two sentences |
| Ask | Changes the design, or you can't tell who is right | Leave it, and list it for the user |

Commit the fixes (`fix: address review feedback` or one commit per
substantive fix), push, then reply and resolve:

```bash
python3 <path-to-this-skill>/scripts/review_threads.py reply <MR-or-PR> <id> --body "Fixed in <short-sha>: <what changed>."
python3 <path-to-this-skill>/scripts/review_threads.py resolve <MR-or-PR> <id>
```

Resolve threads you fixed, and declined threads from bots. Leave declined
threads from humans open so the reviewer can answer. Write replies with
`write-better`.

**AI reviewer loop:** if the repo has an AI reviewer that posts a verdict,
wait for its next run after your push, then repeat this step on its new
findings. Stop when its verdict is approve, when it only repeats findings
you declined, or after three rounds.

## 5. CI

Watch the pipeline for the pushed head (`glab ci status`, `glab ci view`, or
`gh pr checks --watch`). Fix lint, format, type and test failures your change
caused, and commit them separately. If a test fails, re-run it once to check
whether it's flaky. If it is, report it rather than changing the test to hide
it. Failures unrelated to the MR go in the report, not in a fix.

## 6. Description

Update the MR title and description so they match the final diff, with
`useful-mr-descriptions` if installed. Remove claims about code that no
longer exists.

## 7. Report

Tell the user:

- the commits you added, one line each
- every thread: fixed, declined (with reason) or needs a decision
- CI status, and any failures you left alone and why
- what's still needed before merge
