#!/usr/bin/env python3
"""Self-verification script for ai-project-bootstrap-kit (main branch)."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "README.md",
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
    print(f"[OK] templates/AGENTS.md line count = {len(lines)} (<= 60).")


def check_skills_frontmatter() -> None:
    for rel in [
        "optional/skills/compound-lessons/SKILL.md",
        "optional/skills/repo-hygiene/SKILL.md",
    ]:
        text = (ROOT / rel).read_text(encoding="utf-8")
        lines = text.splitlines()
        assert lines and lines[0].strip() == "---", f"{rel} missing opening frontmatter ---"
        assert "---" in lines[1:10], f"{rel} missing closing frontmatter ---"
        fm = "\n".join(lines[1:10])
        assert "name:" in fm and "description:" in fm, f"{rel} missing name/description in frontmatter"
        print(f"[OK] Skill frontmatter valid: {rel}")

def check_tool_agnostic_main() -> None:
    for p in list((ROOT / "templates").rglob("*")) + [ROOT / "BOOTSTRAP_PROMPT.md"]:
        if p.is_file() and p.name != "LICENSE":
            lower = p.read_text(encoding="utf-8").lower()
            for word in ("orca", "antigravity"):
                assert word not in lower, f"Platform-specific word '{word}' found in {p.relative_to(ROOT)}"
    print("[OK] Main branch templates are platform-agnostic.")


def run_router_e2e(cmd_prefix: list[str], label: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        rules_dir = tmp_path / "docs/rules"
        rules_dir.mkdir(parents=True)
        shutil.copy(ROOT / "templates/docs/rules/test-standards.md", rules_dir / "test-standards.md")
        (rules_dir / "hot-path.md").write_text(
            "---\ntitle: Hot Path Guard\npaths:\n  - '*.hot.*'\n---\n# Hot path\n",
            encoding="utf-8",
        )

        # 1. write
        subprocess.run(cmd_prefix + ["write"], cwd=tmp_path, check=True, capture_output=True, text=True)
        # 2. check (LF)
        subprocess.run(cmd_prefix + ["check"], cwd=tmp_path, check=True, capture_output=True, text=True)
        # 3. check (simulate Windows core.autocrlf=true CRLF checkout)
        idx = rules_dir / "INDEX.json"
        idx.write_bytes(idx.read_bytes().replace(b"\n", b"\r\n"))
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
        print(f"[OK] Router e2e + CRLF passed ({label}).")


def main() -> int:
    check_required_files()
    check_agents_md_length()
    check_skills_frontmatter()
    check_tool_agnostic_main()
    run_router_e2e([sys.executable, str(ROOT / "optional/scripts/rule-index.py")], "rule-index.py")
    if shutil.which("node"):
        run_router_e2e(["node", str(ROOT / "optional/scripts/rule-index.mjs")], "rule-index.mjs")
    else:
        print("[SKIP] node not found; skipped rule-index.mjs runtime test.")
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
