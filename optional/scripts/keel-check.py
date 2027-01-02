#!/usr/bin/env python3
"""Read-only checks for worktrees, receipts, architecture and project docs."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

INVARIANTS = "docs/architecture/invariants.md"
LESSON = re.compile(r"^\s*-\s+(?:(?:\[P0\]\s*)?\[Seen:\s*([0-9]+)[x×]\s*\|\s*([0-9]{4}-[0-9]{2}-[0-9]{2})\]|(?:\*\*[^*]+\*\*[：:]\s*)?Seen:?\s*([0-9]+)[x×]\s*\(([0-9]{4}-[0-9]{2}-[0-9]{2})\))")


def git(*args: str, probe: bool = False) -> str | None:
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
        stdout=subprocess.PIPE, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
    )
    if probe and result.returncode == 1:
        return None
    result.check_returncode()
    return result.stdout.decode("utf-8", errors="replace")


def read(path: str) -> str:
    file = Path(path)
    return file.read_text(encoding="utf-8", errors="replace") if file.is_file() else ""


def check_worktrees(items: list) -> None:
    # The first porcelain record is the main worktree, even from a linked checkout.
    for record in git("worktree", "list", "--porcelain", "-z").split("\0\0")[1:]:
        fields = dict(field.split(" ", 1) for field in record.split("\0") if " " in field)
        path = fields.get("worktree", "").replace(os.sep, "/")
        branch = fields.get("branch", "").removeprefix("refs/heads/")
        if not branch.startswith("agent/") and "/agent/" not in path:
            continue
        head = fields.get("HEAD", "")
        merged = bool(head.strip("0")) and git("merge-base", "--is-ancestor", head, "HEAD", probe=True) is not None
        item = {"path": path, "branch": branch, "merged": merged, "message": "not merged into HEAD"}
        if merged:
            item["message"] = "merged into HEAD, confirm clean before removal"
            item["cleanup"] = ["git", "worktree", "remove", "--", path]
        items.append(item)


def check_history(report: dict, window: int) -> None:
    fixes = Counter()
    invariants = read(INVARIANTS)
    last = ""
    if Path(INVARIANTS).is_file():
        last = git("log", "-1", "--no-show-signature", "--format=%H", "--", INVARIANTS).strip()
    unlisted, touches = set(), 0
    # A double NUL separates commits. Single NULs delimit unquoted paths.
    log = git("log", "-n", str(window), "--format=%x00%H %s", "--no-show-signature",
              "--name-only", "--no-renames", "-z")
    for record in log[1:].split("\0\0"):
        header, _, paths = record.partition("\0\n")
        files = paths.split("\0")
        commit, _, subject = header.partition(" ")
        if subject.startswith(("fix:", "fix(")):
            fixes.update({f.split("/", 1)[0] for f in files if "/" in f})
        if last and commit != last:
            modules = {f.split("/", 1)[0] for f in files
                       if "/" in f and not f.startswith((".", "docs/", "tests/", "assets/"))
                       and not f.endswith((".md", ".txt", ".rst"))}
            missing = {m for m in modules if m not in invariants}
            if missing:
                unlisted.update(missing)
                touches += 1
    for module, count in sorted(fixes.items()):
        if count >= 3:
            report["receipts_and_fixes"].append({"path": module, "message": f"{count} fix commits"})

    if not last:
        return
    drift = report["invariants_drift"]
    added = git("diff", "--name-only", "--no-renames", "--diff-filter=A", "-z", last, "HEAD",
                "--", ":(glob)docs/architecture/subsystems/*.md")
    for path in sorted(added.split("\0")):
        if path and not path.endswith("/README.md"):
            drift.append({"path": path, "message": "subsystem added since last invariants.md update"})
    if touches >= window:
        names = ", ".join(sorted(unlisted))
        drift.append({"path": INVARIANTS, "message": f"{touches} commits touched unlisted directories: {names}"})


def check_docs(items: list, today: date) -> None:
    agents = read("AGENTS.md")
    lines = agents.count("\n") + int(bool(agents) and not agents.endswith("\n"))
    if lines > 60:
        items.append({"path": "AGENTS.md", "message": f"{lines} lines exceed 60"})
    if len(agents) > 2000:
        limit = "hard limit 3000" if len(agents) > 3000 else "soft limit 2000"
        items.append({"path": "AGENTS.md", "message": f"{len(agents)} characters exceed {limit}"})

    active, count = True, 0
    for number, line in enumerate(read("LESSONS.md").split("\n"), 1):
        if line.startswith(("## ", "# ")):
            active = line.strip() == "## 活跃条目"
        match = LESSON.match(line) if active else None
        if not match:
            continue
        count += 1
        seen = match.group(1) or match.group(3)
        stamp = match.group(2) or match.group(4)
        reasons = []
        if int(seen) >= 3:
            reasons.append(f"Seen: {seen}x")
        if "[P0]" in line:
            reasons.append("[P0]")
        try:
            if (today - date.fromisoformat(stamp)).days > 60:
                reasons.append(f"last triggered {stamp} (>60 days)")
        except ValueError:
            reasons.append(f"invalid date {stamp}")
        if reasons:
            items.append({"path": f"LESSONS.md:{number}", "message": ", ".join(reasons)})
    if count >= 18:
        items.append({"path": "LESSONS.md", "message": f"{count}/20 active lessons"})


def check(window: int, today: date) -> dict:
    report = {"worktrees": [], "receipts_and_fixes": [], "invariants_drift": [], "docs_health": []}
    for path in sorted(Path(".keel/receipts").glob("*.md")):
        if path.is_file() and not path.is_symlink():
            report["receipts_and_fixes"].append({"path": path.as_posix(), "message": "unconsumed receipt"})
    docs = report["docs_health"]
    check_docs(docs, today)
    if Path(".git").exists() and shutil.which("git"):
        if git("rev-parse", "--verify", "--quiet", "HEAD", probe=True):
            check_worktrees(report["worktrees"])
            check_history(report, window)
        status = git("status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--", "*.contract.*")
        for path in sorted(entry[3:] for entry in status.split("\0") if entry):
            if ".contract." in path.rsplit("/", 1)[-1]:
                docs.append({"path": path, "message": "commit and freeze contract before parallel dispatch"})
    return report


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", default=".")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--commits", default="20")
    parser.add_argument("--today", default=datetime.now(timezone.utc).date().isoformat())
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+", args.commits) or not 1 <= int(args.commits) <= 2147483647:
        parser.error("--commits requires a positive integer up to 2147483647")
    try:
        today = date.fromisoformat(args.today)
        if today.isoformat() != args.today:
            raise ValueError
    except ValueError:
        parser.error("--today requires YYYY-MM-DD")
    try:
        os.chdir(args.root)
        report = check(int(args.commits), today)
    except (OSError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    warnings = 0
    for group, items in report.items():
        for item in items:
            warn = item.get("merged", True)
            warnings += warn
            if not args.json:
                level = "WARN" if warn else "INFO"
                print(f"[{level}] {group} {item['path']}: {item['message']}")
                if "cleanup" in item:
                    print("  git worktree remove -- '" + item["path"].replace("'", "'\\''") + "'")
    if not args.json:
        print(f"{warnings} warning(s)")
    return int(args.strict and warnings > 0)


if __name__ == "__main__":
    raise SystemExit(main())
