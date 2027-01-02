#!/usr/bin/env python3
"""Self-verification script for keel (main branch)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "README.md",
    "CHANGELOG.md",
    "LICENSE",
    "BOOTSTRAP_PROMPT.md",
    "templates/LICENSE",
    "templates/AGENTS.md",
    "templates/LESSONS.md",
    "templates/REVIEW.md",
    "templates/docs/architecture/invariants.md",
    "templates/docs/architecture/subsystems/README.md",
    "templates/docs/plans/TEMPLATE.md",
    "templates/docs/rules/test-standards.md",
    "templates/.github/PULL_REQUEST_TEMPLATE.md",
    "optional/scripts/rule-index.py",
    "optional/scripts/rule-index.mjs",
    "optional/scripts/keel-check.py",
    "optional/scripts/keel-check.mjs",
    "optional/skills/compound-lessons/SKILL.md",
    "optional/skills/repo-hygiene/SKILL.md",
    "optional/skills/task-dispatch/SKILL.md",
]


def check_required_files() -> None:
    missing = [p for p in REQUIRED_FILES if not (ROOT / p).is_file()]
    if missing:
        raise AssertionError(f"Missing required files: {missing}")
    assert not (ROOT / "templates/CLAUDE.md").exists(), "templates/CLAUDE.md must not exist"
    for lic_rel in ("LICENSE", "templates/LICENSE"):
        lic_text = (ROOT / lic_rel).read_text(encoding="utf-8")
        assert "LicenseRef-MITNC-1.1" in lic_text, f"{lic_rel} must use MITNC-1.1"
        assert "Copyright (c) 2026 Nian" in lic_text, f"{lic_rel} must carry owner copyright"
    print(f"[OK] All {len(REQUIRED_FILES)} required files, MITNC-1.1 LICENSE, and no-CLAUDE.md guards passed.")


def check_agents_md_length() -> None:
    agents = (ROOT / "templates/AGENTS.md").read_text(encoding="utf-8")
    lines = agents.splitlines()
    assert len(lines) <= 60, f"templates/AGENTS.md has {len(lines)} lines (limit: 60)"
    assert len(agents) <= 3000, f"templates/AGENTS.md has {len(agents)} characters (limit: 3000)"
    if len(agents) > 2000:
        print("[WARN] templates/AGENTS.md exceeds 2000 Unicode characters.")
    print(f"[OK] templates/AGENTS.md: {len(lines)}/60 lines, {len(agents)}/3000 Unicode characters.")


def check_install() -> None:
    packs = ("rule-index", "compound-lessons", "repo-hygiene", "task-dispatch", "keel-check")
    prompt = (ROOT / "BOOTSTRAP_PROMPT.md").read_text(encoding="utf-8")
    for marker in ("确认卡", "OK"):
        assert marker in prompt, f"BOOTSTRAP_PROMPT.md missing {marker}"
    for number, pack in enumerate(packs, 1):
        assert f"] {number}. {pack}" in prompt, f"Missing card option {pack}"
    print("[OK] Modular install and one-screen confirmation card passed.")


def check_skills_frontmatter() -> None:
    for rel in REQUIRED_FILES:
        if not rel.endswith("/SKILL.md"):
            continue
        text = (ROOT / rel).read_text(encoding="utf-8")
        lines = text.splitlines()
        assert lines and lines[0].strip() == "---", f"{rel} missing opening frontmatter ---"
        end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        assert end_idx is not None, f"{rel} missing closing frontmatter ---"
        fm = "\n".join(lines[1:end_idx])
        assert "name:" in fm and "description:" in fm, f"{rel} missing name/description in frontmatter"
        print(f"[OK] Skill frontmatter valid: {rel}")


def check_tool_agnostic_main() -> None:
    for p in [
        *(ROOT / "templates").rglob("*"),
        ROOT / "BOOTSTRAP_PROMPT.md",
        ROOT / "README.md",
        ROOT / "CHANGELOG.md",
        *(ROOT / "optional/skills").rglob("*.md"),
        *(ROOT / "optional/scripts").rglob("*"),
    ]:
        if p.is_file() and p.name != "LICENSE":
            lower = p.read_text(encoding="utf-8").lower()
            for word in ("orca", "antigravity"):
                assert word not in lower, f"Platform-specific word '{word}' found in {p.relative_to(ROOT)}"
    print("[OK] Main branch templates, scripts, and docs are platform-agnostic.")


def git_runner(cwd: Path):
    def git(*args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                        "-c", "commit.gpgsign=false", *args], cwd=cwd, check=True, capture_output=True)

    return git


def run_router_e2e(cmd_prefix: list[str], label: str) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        rules_dir = tmp_path / "docs/rules"
        rules_dir.mkdir(parents=True)
        shutil.copy(ROOT / "templates/docs/rules/test-standards.md", rules_dir / "test-standards.md")
        (rules_dir / "hot-path.md").write_text(
            "---\ntitle: Hot Path Guard\napplies_to:\n  - '*.hot.*'\n---\n# Hot path\n",
            encoding="utf-8",
        )

        subs = tmp_path / "docs/architecture/subsystems"
        subs.mkdir(parents=True)
        (subs / "README.md").write_bytes(b"# No metadata\n")
        (subs / "legacy.md").write_bytes(b"---\ntitle: Legacy\n---\n")
        (subs / "Core.md").write_bytes(b"---\r\napplies_to:\r\n  - 'core/**'\r\npaths: [core/**, common/**]\r\n---\r\n")
        (subs / "api.md").write_bytes(b'---\ntitle: "foo \'bar\'"\npaths: [\'api/**\']\n---\n')
        # Symlinks (file and directory) must be skipped by both scripts
        os.symlink(rules_dir / "hot-path.md", rules_dir / "link-rule.md")
        os.symlink(subs, rules_dir / "link-dir")
        # 0. --rules-dir DIR without subcommand must exit non-zero and print Usage
        r_missing = subprocess.run(
            cmd_prefix + ["--rules-dir", str(rules_dir)],
            cwd=tmp_path,
            capture_output=True,
            text=True,
        )
        assert r_missing.returncode != 0 and "Usage:" in r_missing.stderr, (
            f"{label}: expected Usage on missing subcommand, got {r_missing.returncode}, {r_missing.stderr!r}"
        )
        # 1. write
        subprocess.run(cmd_prefix + ["write"], cwd=tmp_path, check=True, capture_output=True, text=True)
        # 2. check (LF)
        subprocess.run(cmd_prefix + ["check"], cwd=tmp_path, check=True, capture_output=True, text=True)
        # 3. check (simulate Windows core.autocrlf=true CRLF checkout)
        idx = rules_dir / "INDEX.json"
        index_bytes = idx.read_bytes()
        idx.write_bytes(index_bytes.replace(b"\n", b"\r\n"))
        subprocess.run(cmd_prefix + ["check"], cwd=tmp_path, check=True, capture_output=True, text=True)
        # 4. for test file
        r1 = subprocess.run(
            cmd_prefix + ["for", "src/foo/bar.test.ts"],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        )
        assert "test-standards.md" in r1.stdout, f"{label}: failed to match test-standards.md: {r1.stdout}"
        # 5. for *.hot.* suffix file
        r2 = subprocess.run(
            cmd_prefix + ["for", "src/engine/parser.hot.ts"],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        )
        assert "hot-path.md" in r2.stdout, f"{label}: failed to match hot-path.md: {r2.stdout}"
        entries = json.loads(idx.read_bytes())
        files = [entry["file"] for entry in entries]
        assert entries[0]["paths"] == ["core/**", "common/**"], label
        assert entries[1]["title"] == "foo 'bar'", f"{label}: nested quote title mismatch: {entries[1]}"
        assert files == ["docs/architecture/subsystems/Core.md", "docs/architecture/subsystems/api.md",
                         "docs/rules/hot-path.md", "docs/rules/test-standards.md"], files

        git = git_runner(tmp_path)

        def diff(*args):
            out = subprocess.check_output(cmd_prefix + ["for", "--diff", *args], cwd=tmp_path)
            return [line.split()[1] for line in out.decode().splitlines()]

        git("init", "-b", "main")
        (tmp_path / "engine.hot.rs").write_bytes(b"before")
        git("add", ".")
        git("commit", "-m", "base")
        assert diff() == []
        git("branch", "feature")
        (tmp_path / "main.test.ts").touch()
        git("add", "main.test.ts")
        git("commit", "-m", "main only")
        git("checkout", "feature")
        (tmp_path / "api").mkdir()
        (tmp_path / "api/lib.rs").touch()
        git("add", "api")
        git("commit", "-m", "api")
        (tmp_path / "core").mkdir()
        (tmp_path / "core/中文 file.rs").touch()
        git("add", "core")
        (tmp_path / "engine.hot.rs").write_bytes(b"after")
        (tmp_path / "parser.test.ts").touch()
        # Staged then deleted from working tree must be excluded from default for --diff
        staged_del = tmp_path / "api/staged-del.rs"
        staged_del.touch()
        git("add", "api/staged-del.rs")
        staged_del.unlink()
        assert diff() == [files[0], files[2], files[3]], label
        assert diff("main") == [files[1]], label
        assert diff("HEAD") == []
        print(f"[OK] Router e2e + CRLF + subsystems + Git diff + 4 edge cases passed ({label}).")
        return index_bytes


def run_keel_check_e2e() -> None:
    scripts = ROOT / "optional/scripts"
    commands = [[sys.executable, str(scripts / "keel-check.py")]]
    if shutil.which("node"):
        commands.append(["node", str(scripts / "keel-check.mjs")])
    else:
        print("[SKIP] node not found; skipped keel-check.mjs runtime test.")

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        root = base / "test repo"
        root.mkdir()
        git = git_runner(root)

        def run(*args, code=0, cwd=base):
            outputs = []
            for cmd in commands:
                result = subprocess.run([*cmd, *args], cwd=cwd, capture_output=True)
                assert result.returncode == code, (cmd, args, result.stdout, result.stderr)
                outputs.append(result.stdout)
            assert outputs[0] == outputs[-1], outputs
            return outputs[0]

        def report(*args, code=0):
            return json.loads(run("--root", str(root), "--json", "--today", "2024-03-01", *args, code=code))

        def snapshot():
            # Include untracked files, linked worktrees, refs and index refreshes.
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in base.rglob("*") if p.is_file()}

        empty = {"worktrees": [], "receipts_and_fixes": [], "invariants_drift": [], "docs_health": []}
        assert report("--strict") == empty
        run("--commits", "0", code=2)
        run("--today", "2024-02-30", code=2)
        agents = root / "AGENTS.md"
        agents.write_bytes(("😀\r\n" * 59 + "字" * 1883).encode())
        assert report()["docs_health"] == [{"path": "AGENTS.md", "message": "2001 characters exceed soft limit 2000"}]

        git("init", "-b", "main")
        contract = root / "src/api.contract.ts"
        contract.parent.mkdir()
        contract.touch()
        assert report()["docs_health"][-1]["path"] == "src/api.contract.ts"
        arch = root / "docs/architecture"
        subs = arch / "subsystems"
        subs.mkdir(parents=True)
        (arch / "invariants.md").write_bytes(b"src/ engine/\r\n")
        (subs / "old.md").touch()
        git("add", ".")
        git("commit", "-m", "base")
        done = base / "done tree"
        active = base / "agent/in progress"
        git("worktree", "add", "-b", "agent/done", str(done))
        git("worktree", "add", "-b", "feature", str(active))
        git("-C", str(active), "commit", "--allow-empty", "-m", "in progress")
        git("worktree", "add", "-b", "manual", str(base / "manual"))

        (subs / "README.md").touch()
        (subs / "new.md").touch()
        (subs / "old.md").write_bytes(b"edit")
        (root / "engine").mkdir()
        (root / "api").mkdir()
        (root / "ui").mkdir()
        for i, subject in enumerate(("fix: first", "fix(engine): second", "fix: third")):
            (root / ("api" if i == 1 else "ui") / "code.rs").write_bytes(str(i).encode())
            for name in ("engine/a.rs", "engine/中文 file.rs", "src/api.ts"):
                (root / name).write_bytes(str(i).encode())
            git("add", ".")
            git("commit", "-m", subject)

        receipts = root / ".keel/receipts"
        receipts.mkdir(parents=True)
        (receipts / "agent-done.md").write_bytes(b"receipt\r\n")
        (receipts / "ignore.txt").touch()
        contract.write_bytes(b"modified")
        (root / "new dir").mkdir()
        (root / "new dir/接口.contract.rs").touch()
        agents.write_bytes(("😀\r\n" * 60 + "字" * 2881).encode())
        lessons = (ROOT / "templates/LESSONS.md").read_text(encoding="utf-8")
        lessons += ("- [Seen: 3x | 2024-02-01] repeat\n- [Seen: 1x | 2024-01-01] [P0] urgent\n"
                    "- [Seen: 1x | 2023-12-31] stale\n" + "- [Seen: 1x | 2024-01-01] exactly 60 days\n" * 15
                    + "## 归档\n- [Seen: 9x | 2021-01-01] archived\n")
        (root / "LESSONS.md").write_bytes(lessons.replace("\n", "\r\n").encode())

        before = snapshot()
        full = report("--commits", "3")
        assert report("--strict", "--commits", "3", code=1) == full
        trees = {t["branch"]: t for t in full["worktrees"]}
        assert set(trees) == {"agent/done", "feature"}, trees
        assert trees["agent/done"]["merged"] and trees["agent/done"]["cleanup"] == [
            "git", "worktree", "remove", "--", done.as_posix()]
        assert not trees["feature"]["merged"] and "cleanup" not in trees["feature"]
        assert full["receipts_and_fixes"] == [
            {"path": ".keel/receipts/agent-done.md", "message": "unconsumed receipt"},
            {"path": "engine", "message": "3 fix commits"},
            {"path": "src", "message": "3 fix commits"},
        ], full
        subsystem, stale = full["invariants_drift"]
        assert subsystem["path"] == "docs/architecture/subsystems/new.md"
        assert stale["message"] == "3 commits touched unlisted directories: api, ui"
        docs = full["docs_health"]
        assert [w["message"] for w in docs[:6]] == [
            "61 lines exceed 60", "3001 characters exceed hard limit 3000", "Seen: 3x", "[P0]",
            "last triggered 2023-12-31 (>60 days)", "18/20 active lessons",
        ], docs
        assert [w["path"] for w in docs[6:]] == ["new dir/接口.contract.rs", "src/api.contract.ts"]
        assert report("--commits", "2")["receipts_and_fixes"] == full["receipts_and_fixes"][:1]
        assert report()["invariants_drift"] == full["invariants_drift"][:1]
        assert b"git worktree remove" in run("--today", "2024-03-01", cwd=root)
        assert snapshot() == before, "keel-check changed the fixture or Git metadata"
        print("[OK] keel-check e2e: all four checks, CRLF, dates, strict exits and read-only checks passed.")
        if len(commands) == 2:
            print("[OK] keel-check.py and keel-check.mjs JSON and text output match.")


def main() -> int:
    check_required_files()
    check_agents_md_length()
    check_install()
    check_skills_frontmatter()
    check_tool_agnostic_main()
    py_index = run_router_e2e([sys.executable, str(ROOT / "optional/scripts/rule-index.py")], "rule-index.py")
    if shutil.which("node"):
        js_index = run_router_e2e(["node", str(ROOT / "optional/scripts/rule-index.mjs")], "rule-index.mjs")
        assert py_index == js_index, "Router index bytes differ"
    else:
        print("[SKIP] node not found; skipped rule-index.mjs runtime test.")
    run_keel_check_e2e()
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
