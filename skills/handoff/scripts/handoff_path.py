#!/usr/bin/env python3
"""Pick, find and list handoff documents for the repo you are in.

Handoffs live in ``$HANDOFF_HOME/<repo>/`` (default ``~/.handoffs``). Every jj
workspace and git worktree of one repo shares the same folder, so a handoff
written in a worktree can be resumed from the main checkout and vice versa.

    handoff_path.py new <topic>         print the next free path for <topic>
    handoff_path.py latest [topic]      print the newest handoff (exit 1 if none)
    handoff_path.py list [topic]        print every handoff, newest first
    handoff_path.py transcript [--dir]  print the newest session transcript path

Every path printed is absolute.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

SUFFIX_RE = re.compile(r"-(\d+)\.md$")


def handoff_home() -> Path:
    return Path(os.environ.get("HANDOFF_HOME") or Path.home() / ".handoffs").expanduser()


def run(cmd: list[str], cwd: Path) -> str | None:
    try:
        out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return out.stdout.strip() or None


def main_repo_root(cwd: Path) -> Path:
    """Return the main checkout of the repo containing ``cwd``.

    A secondary jj workspace stores the path to the main repo's ``.jj/repo``
    in its own ``.jj/repo`` file. A git worktree shares the main repo's
    common git dir.
    """
    jj_root = run(["jj", "root", "--ignore-working-copy"], cwd)
    if jj_root:
        pointer = Path(jj_root) / ".jj" / "repo"
        if pointer.is_file():
            store = (pointer.parent / pointer.read_text(encoding="utf-8").strip()).resolve()
            return store.parent.parent
        return Path(jj_root)
    common = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    if common:
        return Path(common).parent
    return cwd


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "session"


def repo_dir(cwd: Path) -> Path:
    return handoff_home() / slug(main_repo_root(cwd).name)


def handoffs(folder: Path, topic: str | None) -> list[Path]:
    pattern = f"handoff-{slug(topic)}-*.md" if topic else "handoff-*.md"
    found = [p for p in folder.glob(pattern) if p.is_file()]
    return sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)


def next_path(folder: Path, topic: str) -> Path:
    used = [
        int(m.group(1))
        for p in folder.glob(f"handoff-{slug(topic)}-*.md")
        if (m := SUFFIX_RE.search(p.name))
    ]
    return folder / f"handoff-{slug(topic)}-{max(used, default=0) + 1}.md"


def project_slug(path: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", str(path).lstrip("/")).strip("-")


def transcript_dirs(cwd: Path) -> list[Path]:
    home = Path.home()
    roots: list[Path] = []
    for candidate in (cwd, main_repo_root(cwd)):
        resolved = candidate.resolve()
        if resolved not in roots:
            roots.append(resolved)
    dirs: list[Path] = []
    for root in roots:
        key = project_slug(root)
        dirs.append(home / ".cursor" / "projects" / key / "agent-transcripts")
        dirs.append(home / ".claude" / "projects" / f"-{key}")
    return dirs


def iter_transcripts(directory: Path) -> Iterator[Path]:
    if not directory.is_dir():
        return
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name.endswith(".jsonl") and entry.is_file():
                yield Path(entry.path)
            elif entry.name != "subagents" and entry.is_dir():
                with os.scandir(entry.path) as nested:
                    for child in nested:
                        if child.name.endswith(".jsonl") and child.is_file():
                            yield Path(child.path)


def latest_transcript(cwd: Path, explicit_dir: Path | None) -> Path | None:
    search_dirs = [explicit_dir.expanduser().resolve()] if explicit_dir else transcript_dirs(cwd)
    return max(
        (p for directory in search_dirs for p in iter_transcripts(directory)),
        key=lambda p: p.stat().st_mtime,
        default=None,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="path inside the repo")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("new").add_argument("topic")
    sub.add_parser("latest").add_argument("topic", nargs="?")
    sub.add_parser("list").add_argument("topic", nargs="?")
    transcript_parser = sub.add_parser("transcript")
    transcript_parser.add_argument("--dir", type=Path, help="explicit transcripts directory")
    args = parser.parse_args(argv)

    repo = args.repo.resolve()

    if args.command == "transcript":
        found_transcript = latest_transcript(repo, args.dir)
        if not found_transcript:
            print("no session transcript found", file=sys.stderr)
            return 1
        print(found_transcript)
        return 0

    folder = repo_dir(repo)

    if args.command == "new":
        folder.mkdir(parents=True, exist_ok=True)
        print(next_path(folder, args.topic))
        return 0

    found = handoffs(folder, args.topic) if folder.is_dir() else []
    if not found:
        print(f"no handoffs in {folder}", file=sys.stderr)
        return 1
    for path in found[:1] if args.command == "latest" else found:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
