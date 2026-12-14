"""Behavior tests for the polish skill's ``review_threads.py``.

Fake ``glab`` and ``gh`` binaries on PATH log their arguments and answer from
fixtures, so no network or forge auth is needed.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from conftest import git, init_repo, run_script

SKILL = "polish"
SCRIPT = "review_threads.py"

FAKE_CLI = r'''#!/usr/bin/env python3
import json, os, sys
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps([os.path.basename(sys.argv[0]), *sys.argv[1:]]) + "\n")
fixtures = json.load(open(os.environ["FAKE_FIXTURES"]))
key = os.path.basename(sys.argv[0])
sys.stdout.write(fixtures.get(key, ""))
'''

GITLAB_PAGE_1 = [
    {"id": "d1", "notes": [
        {"id": 11, "system": False, "resolvable": True, "resolved": False,
         "author": {"username": "ai-bot"}, "body": "Possible bug",
         "position": {"new_path": "src/a.ts", "new_line": 7}},
        {"id": 12, "system": False, "resolvable": True, "resolved": False,
         "author": {"username": "me"}, "body": "Looking"},
    ]},
    {"id": "d2", "notes": [{"id": 21, "system": True, "body": "added 1 commit"}]},
]
GITLAB_PAGE_2 = [
    {"id": "d3", "notes": [{"id": 31, "system": False, "resolvable": True, "resolved": True,
                            "author": {"username": "rev"}, "body": "Done"}]},
    {"id": "d4", "notes": [{"id": 41, "system": False, "resolvable": False,
                            "author": {"username": "ai-bot"}, "body": "Overall: approve"}]},
]

GITHUB_LIST = {"data": {"repository": {"pullRequest": {
    "reviewThreads": {"nodes": [
        {"id": "T1", "isResolved": False, "isOutdated": True, "path": "a.py", "line": 3,
         "comments": {"nodes": [{"author": {"login": "rev"}, "body": "Rename", "url": "u1"},
                                {"author": {"login": "me"}, "body": "Ok", "url": "u2"}]}},
        {"id": "T2", "isResolved": True, "isOutdated": False, "path": "b.py", "line": 9,
         "comments": {"nodes": [{"author": {"login": "rev"}, "body": "Nit", "url": "u3"}]}},
    ]},
    "comments": {"nodes": [{"id": "C1", "author": {"login": "bot"}, "body": "LGTM", "url": "u4"}]},
    "reviews": {"nodes": [{"id": "R1", "author": {"login": "rev"}, "body": "", "url": "u5"}]},
}}}}


@pytest.fixture
def fake(tmp_path: Path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("glab", "gh"):
        path = bin_dir / name
        path.write_text(FAKE_CLI, encoding="utf-8")
        path.chmod(0o755)
    log = tmp_path / "calls.log"
    fixtures = tmp_path / "fixtures.json"
    fixtures.write_text(json.dumps({
        "glab": json.dumps(GITLAB_PAGE_1) + json.dumps(GITLAB_PAGE_2),
        "gh": json.dumps(GITHUB_LIST),
    }), encoding="utf-8")
    env = {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
           "FAKE_LOG": str(log), "FAKE_FIXTURES": str(fixtures)}

    def call(*args: str, cwd: Path | None = None):
        result = run_script(SKILL, SCRIPT, *args, cwd=cwd or tmp_path, env=env)
        calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        log.unlink(missing_ok=True)
        return result, calls

    return call


GITLAB_MR = "https://gitlab.example.com/grp/sub/proj/-/merge_requests/42"
GITHUB_PR = "https://github.com/own/repo/pull/7"


def test_gitlab_list_unresolved(fake) -> None:
    result, calls = fake("list", GITLAB_MR)
    assert result.returncode == 0, result.stderr
    threads = json.loads(result.stdout)
    assert [t["id"] for t in threads] == ["d1"]
    t = threads[0]
    assert (t["author"], t["path"], t["line"], t["body"]) == ("ai-bot", "src/a.ts", 7, "Possible bug")
    assert t["replies"] == [{"author": "me", "body": "Looking"}]
    assert t["url"] == "https://gitlab.example.com/grp/sub/proj/-/merge_requests/42#note_11"
    assert calls[0][:4] == ["glab", "api", "--hostname", "gitlab.example.com"]
    assert calls[0][-1] == "projects/grp%2Fsub%2Fproj/merge_requests/42/discussions?per_page=100"


def test_gitlab_list_all_includes_resolved_and_comments(fake) -> None:
    result, _ = fake("list", GITLAB_MR, "--all")
    threads = {t["id"]: t for t in json.loads(result.stdout)}
    assert set(threads) == {"d1", "d3", "d4"}
    assert threads["d3"]["resolved"] is True
    assert threads["d4"]["resolvable"] is False


def test_gitlab_number_uses_origin_remote(fake, tmp_path: Path) -> None:
    repo = init_repo(tmp_path / "proj")
    git(repo, "remote", "add", "origin", "git@gitlab.example.com:grp/sub/proj.git")
    result, calls = fake("list", "!42", cwd=repo)
    assert result.returncode == 0, result.stderr
    assert calls[0][-1].startswith("projects/grp%2Fsub%2Fproj/merge_requests/42/")


def test_gitlab_reply_and_resolve(fake) -> None:
    _, calls = fake("reply", GITLAB_MR, "d1", "--body", "Fixed in abc123")
    assert calls[0][-5:] == ["-X", "POST", "-f", "body=Fixed in abc123",
                             "projects/grp%2Fsub%2Fproj/merge_requests/42/discussions/d1/notes"]
    _, calls = fake("resolve", GITLAB_MR, "d1")
    assert calls[0][-5:] == ["-X", "PUT", "-f", "resolved=true",
                             "projects/grp%2Fsub%2Fproj/merge_requests/42/discussions/d1"]


def test_github_list(fake) -> None:
    result, calls = fake("list", GITHUB_PR)
    assert result.returncode == 0, result.stderr
    threads = json.loads(result.stdout)
    assert [t["id"] for t in threads] == ["T1"]
    assert threads[0]["outdated"] is True
    assert threads[0]["replies"] == [{"author": "me", "body": "Ok"}]
    assert calls[0][:3] == ["gh", "api", "graphql"]
    assert "--hostname" not in calls[0]
    assert {"owner=own", "name=repo", "number=7"} <= set(calls[0])

    result, _ = fake("list", GITHUB_PR, "--all")
    ids = [t["id"] for t in json.loads(result.stdout)]
    assert ids == ["T1", "T2", "C1"]


def test_github_reply_and_resolve(fake) -> None:
    _, calls = fake("reply", GITHUB_PR, "T1", "--body", "Done")
    assert "addPullRequestReviewThreadReply" in " ".join(calls[0])
    assert {"id=T1", "body=Done"} <= set(calls[0])
    _, calls = fake("resolve", GITHUB_PR, "T1")
    assert "resolveReviewThread" in " ".join(calls[0])
    assert "id=T1" in calls[0]


def test_bad_target(fake) -> None:
    result, calls = fake("list", "not-a-target")
    assert result.returncode == 2
    assert "not an MR/PR URL or number" in result.stderr
    assert calls == []
