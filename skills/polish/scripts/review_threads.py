#!/usr/bin/env python3
"""List, reply to and resolve review threads on a GitLab MR or GitHub PR.

    review_threads.py list <target> [--all]
    review_threads.py reply <target> <thread-id> --body TEXT
    review_threads.py resolve <target> <thread-id>

<target> is an MR/PR URL, or a number (``123``, ``!123``, ``#123``) on the
repo behind the ``origin`` remote of the current directory (``--remote`` to
pick another). GitLab goes through ``glab api``, GitHub through ``gh api
graphql``; both must be authenticated.

``list`` prints a JSON array of unresolved, resolvable threads. ``--all``
adds resolved threads and general comments (``resolvable: false``), which is
where AI reviewers usually post their overall verdict.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from urllib.parse import quote

GITLAB_URL_RE = re.compile(r"^https?://([^/]+)/(.+?)/-/merge_requests/(\d+)")
GITHUB_URL_RE = re.compile(r"^https?://([^/]+)/([^/]+/[^/]+)/pull/(\d+)")
NUMBER_RE = re.compile(r"^[!#]?(\d+)$")
REMOTE_RE = re.compile(r"^(?:[\w.+-]+://)?(?:[^@/]+@)?([^/:]+)[:/](.+?)(?:\.git)?/?$")


class Error(Exception):
    pass


@dataclass
class Target:
    forge: str
    host: str
    repo: str
    number: int


def run(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except FileNotFoundError as exc:
        raise Error(f"{cmd[0]} is not installed") from exc
    except subprocess.CalledProcessError as exc:
        raise Error(f"{' '.join(cmd[:3])} failed: {exc.stderr.strip() or exc.stdout.strip()}") from exc
    return out.stdout


def remote_url(name: str) -> str:
    for cmd in (["git", "remote", "get-url", name], ["jj", "git", "remote", "list"]):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            continue
        if cmd[0] == "git":
            return out.strip()
        for line in out.splitlines():
            remote, _, url = line.partition(" ")
            if remote == name:
                return url.strip()
    raise Error(f"no '{name}' remote here; pass the MR/PR URL instead")


def parse_target(raw: str, remote: str) -> Target:
    if m := GITLAB_URL_RE.match(raw):
        return Target("gitlab", m.group(1), m.group(2), int(m.group(3)))
    if m := GITHUB_URL_RE.match(raw):
        return Target("github", m.group(1), m.group(2), int(m.group(3)))
    if m := NUMBER_RE.match(raw):
        url = remote_url(remote)
        r = REMOTE_RE.match(url)
        if not r:
            raise Error(f"cannot parse remote URL {url!r}")
        host, repo = r.group(1), r.group(2)
        forge = "github" if "github" in host else "gitlab"
        return Target(forge, host, repo, int(m.group(1)))
    raise Error(f"not an MR/PR URL or number: {raw!r}")


def parse_json_stream(text: str) -> list:
    """Parse ``glab api --paginate`` output: one JSON array per page, back to back."""
    decoder, items, pos = json.JSONDecoder(), [], 0
    while pos < len(text):
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos == len(text):
            break
        page, pos = decoder.raw_decode(text, pos)
        items.extend(page if isinstance(page, list) else [page])
    return items


# GitLab


def gitlab_api(t: Target, path: str, *args: str) -> str:
    project = quote(t.repo, safe="")
    return run(["glab", "api", "--hostname", t.host, *args,
                f"projects/{project}/merge_requests/{t.number}/{path}"])


def gitlab_list(t: Target) -> list[dict]:
    raw = parse_json_stream(gitlab_api(t, "discussions?per_page=100", "--paginate"))
    threads = []
    for d in raw:
        notes = [n for n in d.get("notes", []) if not n.get("system")]
        if not notes:
            continue
        first = notes[0]
        resolvable = any(n.get("resolvable") for n in notes)
        position = first.get("position") or {}
        threads.append({
            "id": d["id"],
            "resolvable": resolvable,
            "resolved": resolvable and all(n.get("resolved") for n in notes if n.get("resolvable")),
            "outdated": False,
            "author": (first.get("author") or {}).get("username"),
            "path": position.get("new_path") or position.get("old_path"),
            "line": position.get("new_line") or position.get("old_line"),
            "body": first.get("body", ""),
            "replies": [{"author": (n.get("author") or {}).get("username"), "body": n.get("body", "")}
                        for n in notes[1:]],
            "url": f"https://{t.host}/{t.repo}/-/merge_requests/{t.number}#note_{first['id']}",
        })
    return threads


def gitlab_reply(t: Target, thread: str, body: str) -> None:
    gitlab_api(t, f"discussions/{thread}/notes", "-X", "POST", "-f", f"body={body}")


def gitlab_resolve(t: Target, thread: str) -> None:
    gitlab_api(t, f"discussions/{thread}", "-X", "PUT", "-f", "resolved=true")


# GitHub

GITHUB_LIST_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100) {
        nodes {
          id isResolved isOutdated path line
          comments(first: 50) { nodes { author { login } body url } }
        }
      }
      comments(first: 100) { nodes { id author { login } body url } }
      reviews(last: 50) { nodes { id author { login } body url } }
    }
  }
}
"""


def gh_graphql(t: Target, query: str, **fields: str | int) -> dict:
    cmd = ["gh", "api", "graphql"]
    if t.host != "github.com":
        cmd += ["--hostname", t.host]
    cmd += ["-f", f"query={query}"]
    for key, value in fields.items():
        cmd += ["-F" if isinstance(value, int) else "-f", f"{key}={value}"]
    data = json.loads(run(cmd))
    if data.get("errors"):
        raise Error(f"GitHub GraphQL error: {data['errors'][0].get('message')}")
    return data["data"]


def login(node: dict) -> str | None:
    return (node.get("author") or {}).get("login")


def github_list(t: Target) -> list[dict]:
    owner, name = t.repo.split("/", 1)
    pr = gh_graphql(t, GITHUB_LIST_QUERY, owner=owner, name=name, number=t.number)
    pr = pr["repository"]["pullRequest"]
    threads = []
    for th in pr["reviewThreads"]["nodes"]:
        comments = th["comments"]["nodes"]
        first = comments[0] if comments else {}
        threads.append({
            "id": th["id"],
            "resolvable": True,
            "resolved": th["isResolved"],
            "outdated": th["isOutdated"],
            "author": login(first),
            "path": th.get("path"),
            "line": th.get("line"),
            "body": first.get("body", ""),
            "replies": [{"author": login(c), "body": c.get("body", "")} for c in comments[1:]],
            "url": first.get("url"),
        })
    for node in pr["comments"]["nodes"] + pr["reviews"]["nodes"]:
        if node.get("body", "").strip():
            threads.append({
                "id": node["id"], "resolvable": False, "resolved": False, "outdated": False,
                "author": login(node), "path": None, "line": None,
                "body": node["body"], "replies": [], "url": node.get("url"),
            })
    return threads


def github_reply(t: Target, thread: str, body: str) -> None:
    gh_graphql(t, "mutation($id: ID!, $body: String!) { addPullRequestReviewThreadReply("
                  "input: {pullRequestReviewThreadId: $id, body: $body}) { comment { id } } }",
               id=thread, body=body)


def github_resolve(t: Target, thread: str) -> None:
    gh_graphql(t, "mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) "
                  "{ thread { id } } }", id=thread)


FORGES = {
    "gitlab": (gitlab_list, gitlab_reply, gitlab_resolve),
    "github": (github_list, github_reply, github_resolve),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--remote", default="origin", help="remote used for bare numbers")
    sub = parser.add_subparsers(dest="command", required=True)
    p_list = sub.add_parser("list")
    p_list.add_argument("target")
    p_list.add_argument("--all", action="store_true", help="include resolved threads and comments")
    p_reply = sub.add_parser("reply")
    p_reply.add_argument("target")
    p_reply.add_argument("thread")
    p_reply.add_argument("--body", required=True)
    p_resolve = sub.add_parser("resolve")
    p_resolve.add_argument("target")
    p_resolve.add_argument("thread")
    args = parser.parse_args(argv)

    try:
        target = parse_target(args.target, args.remote)
        list_fn, reply_fn, resolve_fn = FORGES[target.forge]
        if args.command == "list":
            threads = list_fn(target)
            if not args.all:
                threads = [t for t in threads if t["resolvable"] and not t["resolved"]]
            print(json.dumps(threads, indent=2))
        elif args.command == "reply":
            reply_fn(target, args.thread, args.body)
        else:
            resolve_fn(target, args.thread)
    except Error as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
