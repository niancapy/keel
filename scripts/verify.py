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
    packs = ("rule-index", "compound-lessons", "repo-hygiene", "task-dispatch")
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
        *(ROOT / "optional/skills").rglob("*.md"),
        *(ROOT / "optional/scripts").rglob("*"),
    ]:
        if p.is_file() and p.name != "LICENSE":
            lower = p.read_text(encoding="utf-8").lower()
            for word in ("orca", "antigravity"):
                assert word not in lower, f"Platform-specific word '{word}' found in {p.relative_to(ROOT)}"
    print("[OK] Main branch templates, scripts, and docs are platform-agnostic.")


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

        def git(*args):
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                            "-c", "commit.gpgsign=false", *args], cwd=tmp_path, check=True, capture_output=True)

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
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
