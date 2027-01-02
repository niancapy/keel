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
LESSON = re.compile(
    r"^\s*-\s+(?:(?:\[P0\]\s*)?\[Seen:\s*([0-9]+)[x×]\s*\|\s*([0-9]{4}-[0-9]{2}-[0-9]{2})\]"
    r"|(?:\*\*[^*]+\*\*[：:]\s*)?Seen:?\s*([0-9]+)[x×]\s*\((?:[0-9]{4}-[0-9]{2}-[0-9]{2}\s*[,，、]\s*)*([0-9]{4}-[0-9]{2}-[0-9]{2})\))"
)
KNOWN_DIRS = frozenset({
    "apps", "bin", "cmd", "config", "configs", "crates", "docs", "etc",
    "examples", "internal", "lib", "optional", "packages", "pkg", "scripts",
    "src", "templates", "test", "tests", "tools",
})
KNOWN_FILES = frozenset({
    "CODEOWNERS", "Dockerfile", "Justfile", "LICENSE", "Makefile", "README",
})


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


def check_worktrees(items: list, now: int) -> None:
    # The first porcelain record is the main worktree, even from a linked checkout.
    for record in git("worktree", "list", "--porcelain", "-z").split("\0\0")[1:]:
        fields = {}
        for field in record.split("\0"):
            key, _, value = field.partition(" ")
            fields[key] = value
        path = fields.get("worktree", "").replace(os.sep, "/")
        branch = fields.get("branch", "").removeprefix("refs/heads/")
        if not branch.startswith("agent/") and "/agent/" not in path:
            continue
        head = fields.get("HEAD", "")
        merged = bool(head.strip("0")) and git("merge-base", "--is-ancestor", head, "HEAD", probe=True) is not None
        clean, age = False, None
        if "prunable" not in fields and not Path(path).is_symlink() and (Path(path) / ".git").is_file():
            try:
                stamp = git("-C", path, "log", "-1", "--no-show-signature", "--format=%ct").strip()
                clean = not git("-C", path, "status", "--porcelain", "--untracked-files=normal")
                age = (now - int(stamp)) // 3600
            except (OSError, ValueError, subprocess.CalledProcessError):
                clean = False
        reasons = [] if merged else ["not merged into HEAD"]
        if "locked" in fields:
            reasons.append("worktree locked")
        if age is None:
            reasons.append("worktree unavailable")
        else:
            if not clean:
                reasons.append("dirty worktree")
            if age < 24:
                reasons.append("last commit less than 24 hours ago")
        safe = not reasons
        item = {"path": path, "branch": branch, "merged": merged, "clean": clean, "age_hours": age,
                "safe_to_remove": safe, "message": ", ".join(reasons) or "merged, clean and at least 24 hours old"}
        if safe:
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

    raw_refs = re.findall(r"`([^`\n]+)`", agents)
    explicit = {p[2:] for p in raw_refs if p.startswith("./")}
    refs = {p.removeprefix("./") for p in raw_refs}
    for path in sorted(refs):
        if (re.search(r"[\s*?<>[\]{}$|:\\#=]", path) or ".." in path.split("/") or path.startswith(("/", "-", "~"))
                or "..." in path or "…" in path):
            continue
        if path in ("agent/", ".keel/receipts/", "CI/CD") or re.fullmatch(r"[TP][0-9](/[TP][0-9])+", path):
            continue
        if "/" not in path and path not in (
                "AGENTS.md", "LESSONS.md", "REVIEW.md", "LICENSE", "README.md", "CLAUDE.md", "GEMINI.md",
                "CHANGELOG.md", "CONTRIBUTING.md", "package.json", "pyproject.toml", "Cargo.toml", "Makefile"):
            continue
        if "/" in path and path not in explicit and not path.endswith("/"):
            parts = path.split("/")
            if (len(parts) == 2 and "." not in path
                    and parts[0].lower() not in KNOWN_DIRS
                    and parts[1] not in KNOWN_FILES
                    and not Path(parts[0]).is_dir()):
                continue
        if not Path(path).exists() or (path.endswith("/") and not Path(path).is_dir()):
            items.append({"path": path, "message": "missing path referenced in AGENTS.md"})
    for path, text in (("AGENTS.md", agents), (INVARIANTS, read(INVARIANTS))):
        count = text.count("<FILL")
        if count:
            items.append({"path": path, "message": f"{count} unresolved <FILL placeholders"})

    # Headerless legacy lists support Seen checks, but have no explicit section to validate.
    active, count = None, 0
    block_line, block_seen, block_p0 = None, False, False

    def close_block() -> None:
        nonlocal block_line, block_seen, block_p0
        if block_line is not None and not block_seen:
            items.append({"path": f"LESSONS.md:{block_line}", "message": "malformed active lesson"})
        block_line, block_seen, block_p0 = None, False, False

    for number, line in enumerate(read("LESSONS.md").split("\n"), 1):
        if line.startswith(("## ", "# ")):
            close_block()
            active = line.strip() == "## 活跃条目"
            continue
        if active and line.startswith("### "):
            close_block()
            block_line, block_seen, block_p0 = number, False, "[P0]" in line
            continue
        if active is False or not re.match(r"^-(?:\s|$)", line):
            continue
        match = LESSON.match(line)
        if not match:
            if active and block_line is None:
                items.append({"path": f"LESSONS.md:{number}", "message": "malformed active lesson"})
            continue
        if block_line is not None:
            block_seen = True
        count += 1
        seen = match.group(1) or match.group(3)
        stamp = match.group(2) or match.group(4)
        reasons = []
        if int(seen) >= 3:
            reasons.append(f"Seen: {seen}x")
        if "[P0]" in line or block_p0:
            reasons.append("[P0]")
        try:
            if (today - date.fromisoformat(stamp)).days > 60:
                reasons.append(f"last triggered {stamp} (>60 days)")
        except ValueError:
            reasons.append(f"invalid date {stamp}")
        if reasons:
            items.append({"path": f"LESSONS.md:{number}", "message": ", ".join(reasons)})
    close_block()
    if count >= 18:
        items.append({"path": "LESSONS.md", "message": f"{count}/20 active lessons"})


def markdown_files(folder: str) -> list[str]:
    directory = Path(folder)
    if directory.is_symlink() or directory.parent.is_symlink():
        return []
    return sorted(p.as_posix() for p in directory.glob("*.md") if not p.is_symlink() and p.is_file())


def collect_candidates(path: str, items: list) -> None:
    if path.endswith("/TEMPLATE.md"):
        return
    active, current = False, None
    for number, raw in enumerate(read(path).split("\n"), 1):
        line = raw.strip()
        field = re.match(r"^(?:[-*+]\s+|#{1,6}\s+)?(?:\*\*)?候选错题(?:\*\*)?\s*(?:[:：](?:\*\*)?\s*|$)", line)
        if field:
            active, current = True, None
            line = line[field.end():].strip()
        elif not active:
            continue
        elif re.match(r"^(?:#|---|(?:[-*+]\s+)?(?:\*\*[^*]+(?:\*\*\s*[:：]|[:：]\*\*)|(?:实跑验证|冻结接口|验证结果)\s*[:：]))", line):
            active = False
            continue
        bullet = re.match(r"^([-*+]|[0-9]+[.)])\s+", line)
        if bullet:
            line = line[bullet.end():].strip()
        if not line or line.startswith("<!--"):
            continue
        if current and not bullet and raw == raw.lstrip():
            active = False
            continue
        value = line.strip("`* 。.（）()")
        if (value.lower() in ("", "-", "无", "暂无", "无错题", "none", "n/a", "待填", "待补充", "…", "tbd")
                or "<FILL" in value
                or re.match(r"^(?:无\s*[/／]|<[^>]*>$|无[（(])", value)):
            if field:
                active = False
            current = None
            continue
        if current and not bullet:
            current["text"] += " " + line
        else:
            current = {"path": path, "line": number, "text": line}
            items.append(current)


def check(window: int, now: datetime, candidates: bool) -> dict:
    report = {"worktrees": [], "receipts_and_fixes": [], "invariants_drift": [], "docs_health": []}
    receipts = markdown_files(".keel/receipts")
    for path in receipts:
        report["receipts_and_fixes"].append({"path": path, "message": "unconsumed receipt"})
    if candidates:
        report["candidates"] = []
        for path in receipts + markdown_files("docs/plans"):
            collect_candidates(path, report["candidates"])
    docs = report["docs_health"]
    check_docs(docs, now.date())
    if Path(".git").exists() and shutil.which("git"):
        if git("rev-parse", "--verify", "--quiet", "HEAD", probe=True):
            check_worktrees(report["worktrees"], int(now.timestamp()))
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
    parser.add_argument("--today", help="use midnight UTC on YYYY-MM-DD")
    parser.add_argument("--candidates", action="store_true", help="list candidate lessons from receipts and plans")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+", args.commits) or not 1 <= int(args.commits) <= 2147483647:
        parser.error("--commits requires a positive integer up to 2147483647")
    try:
        now = datetime.now(timezone.utc)
        if args.today is not None:
            today = date.fromisoformat(args.today)
            if today.isoformat() != args.today:
                raise ValueError
            now = datetime(today.year, today.month, today.day, tzinfo=timezone.utc)
    except ValueError:
        parser.error("--today requires YYYY-MM-DD")
    try:
        os.chdir(args.root)
        report = check(int(args.commits), now, args.candidates)
    except (OSError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    warnings = 0
    for group, items in report.items():
        if group == "candidates":
            if not args.json:
                print(f"[INFO] candidates ({len(items)})")
                for item in items:
                    print(f"  {item['path']}:{item['line']}: {item['text']}")
            continue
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
