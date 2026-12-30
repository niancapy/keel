#!/usr/bin/env python3
"""Zero-dependency path & filename-suffix rule router (write / check / for)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DEFAULT_RULES_DIR = Path("docs/rules")
DEFAULT_INDEX_FILE = Path("docs/rules/INDEX.json")


def parse_frontmatter(text: str) -> dict:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}

    meta: dict = {"paths": []}
    in_paths = False
    for raw in lines[1:end_idx]:
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        if re.match(r"^[a-zA-Z0-9_-]+\s*:", line):
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key == "paths":
                in_paths = True
                if val.startswith("[") and val.endswith("]"):
                    items = [x.strip().strip('"').strip("'") for x in val[1:-1].split(",") if x.strip()]
                    meta["paths"].extend(items)
                    in_paths = False
            else:
                in_paths = False
                meta[key] = val
        elif in_paths and line.lstrip().startswith("- "):
            item = line.lstrip()[2:].strip().strip('"').strip("'")
            if item:
                meta["paths"].append(item)
    return meta


def glob_to_regex(pattern: str) -> re.Pattern:
    pattern = pattern.replace("\\", "/").lstrip("./")
    i, n = 0, len(pattern)
    out = ["^"]
    while i < n:
        c = pattern[i]
        if c == "*":
            if i + 1 < n and pattern[i + 1] == "*":
                if i + 2 < n and pattern[i + 2] == "/":
                    out.append("(?:.*/)?")
                    i += 3
                else:
                    out.append(".*")
                    i += 2
            else:
                out.append("[^/]*")
                i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    out.append("$")
    return re.compile("".join(out))


def match_path(target: str, pattern: str) -> bool:
    norm_target = target.replace("\\", "/").lstrip("./")
    norm_pat = pattern.replace("\\", "/").lstrip("./")
    if "/" not in norm_pat:
        # Match against basename as well for convenient suffix patterns like *.hot.*
        if glob_to_regex(norm_pat).match(norm_target.rsplit("/", 1)[-1]):
            return True
    return bool(glob_to_regex(norm_pat).match(norm_target))


def build_index(rules_dir: Path, root: Path) -> list[dict]:
    entries = []
    if not rules_dir.exists():
        return entries
    for md in sorted(rules_dir.rglob("*.md")):
        rel = md.resolve().relative_to(root.resolve()).as_posix()
        meta = parse_frontmatter(md.read_text(encoding="utf-8"))
        paths = meta.get("paths") or []
        if not paths:
            continue
        entries.append(
            {
                "file": rel,
                "title": meta.get("title", md.stem),
                "paths": paths,
            }
        )
    return entries


def cmd_write(rules_dir: Path, index_file: Path, root: Path) -> int:
    entries = build_index(rules_dir, root)
    index_file.parent.mkdir(parents=True, exist_ok=True)
    index_file.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(entries)} rule entries to {index_file}")
    return 0


def cmd_check(rules_dir: Path, index_file: Path, root: Path) -> int:
    expected = json.dumps(build_index(rules_dir, root), ensure_ascii=False, indent=2) + "\n"
    if not index_file.exists():
        print(f"Missing index file: {index_file}", file=sys.stderr)
        return 1
    actual = index_file.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if actual != expected:
        print(f"Index out of date: {index_file}. Run `rule-index.py write`.", file=sys.stderr)
        return 1
    print(f"OK: {index_file} is up to date.")
    return 0


def cmd_for(targets: list[str], rules_dir: Path, index_file: Path, root: Path) -> int:
    if not targets:
        print("Usage: rule-index.py for <path> [<path> ...]", file=sys.stderr)
        return 2
    if index_file.exists():
        entries = json.loads(index_file.read_text(encoding="utf-8"))
    else:
        entries = build_index(rules_dir, root)

    matched = []
    seen = set()
    for entry in entries:
        if any(match_path(t, p) for t in targets for p in entry["paths"]):
            if entry["file"] not in seen:
                seen.add(entry["file"])
                matched.append(entry)

    if not matched:
        print("No matching rules.")
        return 0
    for item in matched:
        print(f"- {item['file']} ({item['title']})")
    return 0


def main(argv: list[str]) -> int:
    root = Path.cwd()
    rules_dir = DEFAULT_RULES_DIR
    index_file = DEFAULT_INDEX_FILE

    args = list(argv)
    if len(args) >= 3 and args[0] == "--rules-dir":
        rules_dir = Path(args[1])
        index_file = rules_dir / "INDEX.json"
        args = args[2:]

    if not args:
        print("Usage: rule-index.py [--rules-dir DIR] <write|check|for> [paths...]", file=sys.stderr)
        return 2

    cmd = args[0]
    if cmd == "write":
        return cmd_write(rules_dir, index_file, root)
    if cmd == "check":
        return cmd_check(rules_dir, index_file, root)
    if cmd == "for":
        return cmd_for(args[1:], rules_dir, index_file, root)

    print(f"Unknown command: {cmd}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
