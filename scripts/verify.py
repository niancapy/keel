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
    "scripts/keel-init.py",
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
    assert len(agents) <= 2000, f"templates/AGENTS.md has {len(agents)} characters (template limit: 2000)"
    print(f"[OK] templates/AGENTS.md: {len(lines)}/60 lines, {len(agents)}/2000 Unicode characters.")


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
        ROOT / "scripts/keel-init.py",
        *(ROOT / "optional/skills").rglob("*.md"),
        *(ROOT / "optional/scripts").rglob("*"),
    ]:
        if p.is_file() and p.name != "LICENSE":
            lower = p.read_text(encoding="utf-8").lower()
            for word in ("orca", "antigravity"):
                assert word not in lower, f"Platform-specific word '{word}' found in {p.relative_to(ROOT)}"
    print("[OK] Main branch templates, scripts, and docs are platform-agnostic.")


def git_runner(cwd: Path):
    if cwd.resolve() == ROOT:
        raise ValueError("Git fixtures must run outside the Keel repository")

    def git(*args, stamp="2024-02-29T00:00:00Z"):
        env = dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        result = subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                                 "-c", "commit.gpgsign=false", *args], cwd=cwd, check=True, env=env, capture_output=True)
        return result.stdout.decode().strip()

    return git


def fixture_commit(root: Path, subject: str, ref="HEAD") -> str:
    git = git_runner(root)
    parent = ["-p", "HEAD"] if git("rev-list", "--all", "-1") else []
    git("add", "-A")
    oid = git("commit-tree", git("write-tree"), *parent, "-m", subject)
    git("update-ref", ref, oid)
    return oid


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

        git("init", "-b", "feature")
        (tmp_path / "engine.hot.rs").write_bytes(b"before")
        fixture_commit(tmp_path, "base")
        assert diff() == []
        (tmp_path / "main.test.ts").touch()
        fixture_commit(tmp_path, "main only", ref="refs/heads/main")
        (tmp_path / "main.test.ts").unlink()
        (tmp_path / "api").mkdir()
        (tmp_path / "api/lib.rs").touch()
        fixture_commit(tmp_path, "api")
        (tmp_path / "core").mkdir()
        (tmp_path / "core/中文 file.rs").touch()
        # Staged then deleted from working tree must be excluded from default for --diff
        staged_del = tmp_path / "api/staged-del.rs"
        staged_del.touch()
        git("add", "-A")
        staged_del.unlink()
        (tmp_path / "engine.hot.rs").write_bytes(b"after")
        (tmp_path / "parser.test.ts").touch()
        assert diff() == [files[0], files[2], files[3]], label
        assert diff("main") == [files[1]], label
        assert diff("HEAD") == []
        print(f"[OK] Router e2e + CRLF + subsystems + Git diff + 4 edge cases passed ({label}).")
        return index_bytes


def run_keel_init_e2e() -> None:
    cmd = [sys.executable, str(ROOT / "scripts/keel-init.py")]
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        root = base / "target repo"
        root.mkdir()

        def run(*args, code=0):
            result = subprocess.run([*cmd, *args], cwd=base, capture_output=True)
            assert result.returncode == code, (args, result.stdout, result.stderr)
            return result.stdout

        def probe():
            before = snapshot(base)
            output = run("probe", "--root", str(root), "--json")
            data = json.loads(output)
            assert output.decode().strip() == json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            assert snapshot(base) == before, "probe changed the project or Git metadata"
            return data

        assert b"probe" in run("--help") and b"--packs" in run("apply", "--help")
        run(code=2)
        run("probe", code=2)
        run("apply", "--root", str(root), code=2)
        empty = probe()
        assert empty["mode"] == "init" and empty["recommended_packs"] == [] and empty["size"] == "tiny"
        assert empty["skills_dir"] == ".agents/skills" and not list(root.iterdir())
        makefile = root / "Makefile"
        makefile.write_bytes(b".PHONY: build check\nbuild: deps\ncheck :\ntest := not-a-target\n")
        info = probe()
        assert "Makefile" in info["stack"] and info["commands"] == {"build": "make build", "check": "make check"}
        text = run("probe", "--root", str(root))
        assert b"Makefile" in text and b"make check" in text and b"{" not in text
        makefile.unlink()
        git = git_runner(root)
        git("init", "-b", "main")
        (root / "package.json").write_bytes(b'{"scripts":{"lint":"eslint .","build":"tsc","test":"test"}}')
        (root / "pnpm-lock.yaml").touch()
        (root / "tsconfig.json").touch()
        (root / ".github/workflows").mkdir(parents=True)
        (root / ".claude/skills").mkdir(parents=True)
        (root / "CLAUDE.md").touch()
        (root / "GEMINI.md").touch()
        (root / "rare").mkdir()
        (root / "rare/a").touch()
        tip = fixture_commit(root, "fix: outside window")
        for _ in range(36):
            tip = git("commit-tree", "HEAD^{tree}", "-p", tip, "-m", "no changes")
        git("update-ref", "HEAD", tip)
        (root / "src").mkdir()
        for i, subject in enumerate(("fix: first", "fix(core): second", "fix: third", "fix(no colon)")):
            for path in ("src/a", "src/b"):
                (root / path).write_bytes(str(i).encode())
            if i != 2:
                (root / "rare/a").write_bytes(str(i).encode())
            fixture_commit(root, subject)
        info = probe()
        assert info["recommended_packs"] == [2, 4] and info["skills_dir"] == ".claude/skills"
        assert "TypeScript" in info["stack"] and info["package_managers"] == ["pnpm"]
        assert info["ci"] and info["lint"] and info["commands"]["build"] == "pnpm run build"
        assert info["existing"]["CLAUDE.md"] and info["existing"]["GEMINI.md"]
        assert info["fix_hotspots"] == [{"path": "src", "count": 3}], info
        (root / "pnpm-workspace.yaml").touch()
        assert probe()["recommended_packs"] == [1, 2, 3, 4, 5]
        assert b"monorepo" in run("probe", "--root", str(root))
        (root / "pnpm-workspace.yaml").unlink()
        for i in range(500 - info["file_count"]):
            (root / "src" / str(i)).touch()
        large = probe()
        assert large["size"] == "large" and large["recommended_packs"] == [1, 2, 3, 4, 5]

        root = base / "invalid"
        root.mkdir()
        target = ["apply", "--root", str(root)]
        for packs in ("", "0", "6", "1,1", "1,", "none,2", "all,3", "1,x"):
            run(*target, "--runtime", "py", "--packs", packs, code=2)
        run(*target, "--runtime", "ruby", "--packs", "all", code=2)
        run("apply", "--root", str(base / "absent"), "--runtime", "py", "--packs", "none", code=2)
        install = [*target, "--runtime", "py", "--packs", "all"]
        for rel in ("", ".", "..", "a/../../escape", str(base), "C:\\temp", ".git/hooks", "AGENTS.md/skills"):
            run(*install, "--skills-dir", rel, code=2)
        assert not list(root.iterdir())
        for rel in ("scripts", "docs", ".agents", "LICENSE"):
            link = root / rel
            link.symlink_to(base / "absent" if rel == "LICENSE" else base)
            before = snapshot(base)
            run(*install, code=2)
            assert snapshot(base) == before and list(root.iterdir()) == [link]
            link.unlink()

        # Exercise the portable write path even on systems with POSIX directory descriptors.
        portable = ("import os, runpy, sys\n"
                    "os.supports_dir_fd = set()\n"
                    "os.__dict__.pop('fchmod', None)\n"
                    "sys.argv.pop(0)\n"
                    "runpy.run_path(sys.argv[0], run_name='__main__')")
        text = subprocess.check_output([sys.executable, "-c", portable, cmd[1], *install], cwd=base)
        assert b"created (14)" in text and b"skipped (0)" in text and b"{" not in text
        assert b"python3 scripts/keel-check.py" in text and b"3 skills" in text
        assert b"skipped (14)" in run(*install)

        root = base / "root skill"
        (root / "demo").mkdir(parents=True)
        (root / "demo/SKILL.md").touch()
        agents_file = root / "AGENTS.md"
        agents_file.write_bytes(b"`./demo/SKILL.md`\n")
        assert probe()["skills_dir"] == ".agents/skills"
        (root / "custom/skills/other").mkdir(parents=True)
        (root / "custom/skills/other/SKILL.md").touch()
        agents_file.write_bytes(b"`./demo/SKILL.md` `./custom/skills/other/SKILL.md`\n")
        folder = probe()["skills_dir"]
        assert folder == "custom/skills"
        run("apply", "--root", str(root), "--packs", "2", "--runtime", "py", "--skills-dir", folder)
        assert (root / folder / "compound-lessons/SKILL.md").is_file()

        required = {p.removeprefix("templates/") for p in REQUIRED_FILES if p.startswith("templates/")}
        subs = "docs/architecture/subsystems/README.md"
        skills = {2: "compound-lessons", 3: "repo-hygiene", 4: "task-dispatch"}
        for runtime, runner, ext in (("py", "python3", "py"), ("node", "node", "mjs")):
            for selection, packs in (("all", [1, 2, 3, 4, 5]), ("none", []), ("1,3", [1, 3]), ("2,4,5", [2, 4, 5])):
                root = base / (runtime + "-" + selection)
                root.mkdir()
                args = ["apply", "--root", str(root), "--runtime", runtime, "--packs", selection, "--json"]
                folder = ".agents/skills" if selection == "all" else "local/技能"
                if selection == "1,3":
                    folder = "rule-index-local/skills"
                if folder != ".agents/skills":
                    args.extend(["--skills-dir", folder])
                data = json.loads(run(*args))
                agents = (root / "AGENTS.md").read_text(encoding="utf-8")
                assert len(agents) <= 2000 and len(agents.splitlines()) <= 60
                assert "Post-Merge Gate" in agents and ".keel/receipts/" in agents and "24 小时" in agents
                assert data["replacements"]["AGENTS.md"] and not data["skipped"]
                expected = required.copy() if 1 in packs else required - {subs}
                for number, name in skills.items():
                    rel = f"{folder}/{name}/SKILL.md"
                    assert (rel in agents) == (number in packs) and (name in agents) == (number in packs)
                    if number in packs:
                        expected.add(rel)
                        assert (root / rel).read_bytes() == (ROOT / "optional/skills" / name / "SKILL.md").read_bytes()
                for number, name in ((1, "rule-index"), (5, "keel-check")):
                    script = f"scripts/{name}.{ext}"
                    assert (f"scripts/{name}." in agents) == (number in packs)
                    assert f"`{name}" not in agents.replace(folder, "")
                    if number in packs:
                        expected.add(script)
                        assert f"{runner} {script}" in agents
                        assert (root / script).read_bytes() == (ROOT / "optional" / script).read_bytes()
                assert set(data["created"]) == expected == {
                    p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
                for rel in required - {subs, "AGENTS.md"}:
                    assert (root / rel).read_bytes() == (ROOT / "templates" / rel).read_bytes()
                if 1 in packs:
                    router = f"scripts/rule-index.{ext}"
                    assert f"{runner} {router} write" in (root / subs).read_text(encoding="utf-8")
                    assert f"{runner} {router} for --diff" in agents and f"{runner} {router} for <path>" in agents
                git_runner(root)("init", "-b", "main")
                if shutil.which(runner):
                    if 1 in packs:
                        for action in (["write"], ["check"], ["for", "--diff"]):
                            subprocess.run([runner, router, *action], cwd=root, check=True, capture_output=True)
                    if 5 in packs:
                        out = subprocess.check_output([runner, f"scripts/keel-check.{ext}", "--json"], cwd=root)
                        assert [w["path"] for w in json.loads(out)["docs_health"]] == [
                            "AGENTS.md", "docs/architecture/invariants.md"]
                info = probe()
                assert info["mode"] == "upgrade" and info["keel_template"] == "v2.0"
                if set(packs).intersection(skills):
                    assert info["skills_dir"] == folder
                (root / "AGENTS.md").write_bytes(b"custom")
                (root / "LICENSE").write_bytes(b"custom license")
                before = snapshot(root)
                again = json.loads(run(*args))
                assert set(again["skipped"]) == expected and not again["created"] and not again["replacements"]
                assert snapshot(root) == before
                if not packs:
                    args[args.index("none")] = "all"
                    upgrade = json.loads(run(*args))
                    assert set(upgrade["skipped"]) == expected and len(upgrade["created"]) == 6
                    assert set(upgrade["replacements"]) == {subs}
                    assert (root / "AGENTS.md").read_bytes() == b"custom"
                    assert (root / "LICENSE").read_bytes() == b"custom license"
        print("[OK] keel-init read-only probe, pack selection, installed commands, upgrades and path guards passed.")


def snapshot(base: Path) -> dict:
    # Include untracked files, linked worktrees, refs and index refreshes.
    return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in base.rglob("*") if p.is_file()}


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

        empty = {"worktrees": [], "receipts_and_fixes": [], "invariants_drift": [], "docs_health": []}
        assert report("--strict") == empty
        agents = root / "AGENTS.md"
        agents.write_text(
            "`./lib/foo.rs` `lib/foo.rs` `config/check.yaml` `bin/check` `etc/.env` `API/README` `./lib/real.rs`\n"
            "`https://example.org/lib/a.rs` `//example.org/b.rs` `--config=config/a.yaml` `lib/*.rs`\n"
            "`config/<env>.yaml` `lib/{name}.rs` `../out/x.rs` `invariants.md` `agent/` `.keel/receipts/`\n"
            "`scripts/lint --fix` `python3 scripts/check.py` `CI/CD` `T2/T3` `owner/repo` `Worker/Coordinator`", encoding="utf-8")
        (root / "lib").mkdir()
        (root / "lib/real.rs").touch()
        assert [item["path"] for item in report()["docs_health"]] == [
            "API/README", "bin/check", "config/check.yaml", "etc/.env", "lib/foo.rs"]
        agents.write_bytes(b"`lib/real.rs/` `lib/`\n")
        if len(commands) == 2:
            # Simulate an existence check that normalizes trailing slashes, with real file and directory stats.
            shim = base / "normalize.cjs"
            shim.write_bytes(b"const fs = require('node:fs'), exists = fs.existsSync;\n"
                             b"fs.existsSync = p => exists(p === 'lib/real.rs/' ? 'lib/real.rs' : p);\n")
        before = snapshot(base)
        directory_report = report()
        assert directory_report["docs_health"] == [
            {"path": "lib/real.rs/", "message": "missing path referenced in AGENTS.md"}]
        if len(commands) == 2:
            out = subprocess.check_output(["node", "--require", str(shim), commands[1][1], "--json"], cwd=root)
            assert json.loads(out) == directory_report
        assert snapshot(base) == before
        agents.unlink()
        lessons_file = root / "LESSONS.md"
        lessons_file.write_text("- 说明文字\n- **旧条目**：Seen 3× (2024-02-29)\n", encoding="utf-8")
        assert report()["docs_health"] == [{"path": "LESSONS.md:2", "message": "Seen: 3x"}]
        lessons_file.write_text(
            "- 说明文字\n## 活跃条目\n- [Seen: 1x | 2024-02-29] 示例\n  - 解释\n"
            "- 畸形条目\n## 归档\n- 旧说明\n", encoding="utf-8")
        assert report()["docs_health"] == [{"path": "LESSONS.md:5", "message": "malformed active lesson"}]
        lessons_file.write_text(
            "## 活跃条目\n### 多行块条目\n- **证据**：abc\n- **做法**：xyz\n"
            "- **计数**：Seen 2× (2024-01-01, 2024-02-28) | 状态：active\n"
            "### [P0] 严重问题\n- **证据**：def\n- **计数**：Seen 1× (2024-02-28) | 状态：active\n"
            "### 缺计数的块\n- **证据**：ghi\n## 归档\n- 忽略\n", encoding="utf-8")
        assert report()["docs_health"] == [
            {"path": "LESSONS.md:8", "message": "[P0]"},
            {"path": "LESSONS.md:9", "message": "malformed active lesson"},
        ]
        lessons_file.unlink()
        plans = root / "docs/plans"
        plans.mkdir(parents=True)
        (plans / "TEMPLATE.md").write_text("候选错题: ignored\n", encoding="utf-8")
        (plans / "task.md").write_text(
            "- **候选错题**：<同轻量卡，附证据路径或测试名>\n- **候选错题:** 无\n"
            "## 候选错题\n- 无 / `<踩坑点>`\n- 丢失边界\n  复现见 test_a\n* 缺少超时\n"
            "## 其他\n- 不提取\n", encoding="utf-8")
        plan_candidates = [{"path": "docs/plans/task.md", "line": 5, "text": "丢失边界 复现见 test_a"},
                           {"path": "docs/plans/task.md", "line": 7, "text": "缺少超时"}]
        assert report("--strict", "--candidates") == {**empty, "candidates": plan_candidates}
        assert b"0 warning(s)" in run("--strict", "--candidates", cwd=root)
        assert b"candidates" not in run(cwd=root)
        edge = plans / "edge.md"
        edge.write_text("## 候选错题\n- <Form> 重复提交\n- <T> 类型丢失\n- <纯占位>\n", encoding="utf-8")
        assert report("--candidates")["candidates"] == [
            {"path": "docs/plans/edge.md", "line": 2, "text": "<Form> 重复提交"},
            {"path": "docs/plans/edge.md", "line": 3, "text": "<T> 类型丢失"},
            *plan_candidates,
        ]
        edge.write_text("- **候选错题**：遗漏校验\n- **验证结果：** 通过\n- 后续字段\n"
                        "- **候选错题**: 缺少断言\n- **验证结果:** 通过\n- 后续字段\n", encoding="utf-8")
        before = snapshot(base)
        assert report("--candidates")["candidates"] == [
            {"path": "docs/plans/edge.md", "line": 1, "text": "遗漏校验"},
            {"path": "docs/plans/edge.md", "line": 4, "text": "缺少断言"},
            *plan_candidates,
        ]
        assert b"[INFO] candidates (4)" in run("--strict", "--candidates", cwd=root)
        assert snapshot(base) == before
        edge.unlink()
        run("--commits", "0", code=2)
        run("--today", "2024-02-30", code=2)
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
        fixture_commit(root, "base")
        done = base / "done tree"
        active = base / "agent/in progress"
        git("worktree", "add", "-b", "agent/done", str(done))
        git("worktree", "add", "-b", "feature", str(active))
        fixture_commit(active, "in progress")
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
            fixture_commit(root, subject)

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

        before = snapshot(base)
        full = report("--commits", "3")
        assert report("--strict", "--commits", "3", code=1) == full
        trees = {t["branch"]: t for t in full["worktrees"]}
        assert set(trees) == {"agent/done", "feature"}, trees
        assert trees["agent/done"]["merged"] and trees["agent/done"]["cleanup"] == [
            "git", "worktree", "remove", "--", done.as_posix()]
        assert not trees["feature"]["merged"] and "cleanup" not in trees["feature"]
        assert trees["agent/done"]["clean"] and trees["agent/done"]["age_hours"] == 24
        assert trees["agent/done"]["safe_to_remove"] and not trees["feature"]["safe_to_remove"]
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
        assert snapshot(base) == before, "keel-check changed the fixture or Git metadata"

        dirty = base / "dirty"
        git("worktree", "add", "-b", "agent/dirty", str(dirty))
        (dirty / "untracked").touch()
        for name, options in (("locked", []), ("reserved", ["--reason", "in use"])):
            git("worktree", "add", "-b", f"agent/{name}", str(base / name))
            git("worktree", "lock", *options, str(base / name))
        records = git("worktree", "list", "--porcelain", "-z").split("\0")
        assert "locked" in records and "locked in use" in records
        missing = base / "missing"
        git("worktree", "add", "-b", "agent/missing", str(missing))
        missing.rename(base / "moved")
        young = git("commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "young", stamp="2024-02-29T00:00:01Z")
        git("update-ref", "HEAD", young)
        git("worktree", "add", "-b", "agent/young", str(base / "young"))
        agents.write_text(
            "`docs/lost.md` `scripts/absent.py` `.agents/skills/x/SKILL.md` `REVIEW.md` `LESSONS.md`\n"
            "`./docs/lost.md` `docs/plans/` `docs/*.md` `scripts/check.py --json` `.agents/<name>`\n"
            "`invariants.md` `agent/` `.keel/receipts/` `fix(scope):` `docs/../else` `<FILL>` <FILL: cmd>",
            encoding="utf-8")
        (arch / "invariants.md").write_text("<FILL> <FILL:a> <FILL:b>", encoding="utf-8")
        (root / "LESSONS.md").write_text(
            "# LESSONS\n## 规则\n- 忽略\n## 活跃条目\n- malformed\n"
            "- **旧条目**：Seen 1× (2024-02-28)\n- Seen: 3x (2024-02-28)\n## 归档\n- 忽略\n",
            encoding="utf-8")
        (receipts / "agent-done.md").write_bytes(
            ("- **候选错题**：重复请求\r\n- **实跑验证**：通过\r\n候选错题:\r\n"
             "  1. 未校验返回值\r\n  2. 无\r\n- **候选错题**：`<FILL>`\r\n"
             "- **候选错题**：无\r\n- 验证结果：通过\r\n"
             "- **候选错题**：无\r\n- 其他说明：无需处理\r\n").encode())
        before = snapshot(base)
        extra = report("--candidates", "--strict", code=1)
        assert {k: v for k, v in extra.items() if k != "candidates"} == report()
        assert extra["candidates"] == [
            {"path": ".keel/receipts/agent-done.md", "line": 1, "text": "重复请求"},
            {"path": ".keel/receipts/agent-done.md", "line": 4, "text": "未校验返回值"},
            *plan_candidates,
        ], extra
        trees = {t["branch"]: t for t in extra["worktrees"]}
        assert trees["agent/dirty"]["merged"] and not trees["agent/dirty"]["clean"]
        assert trees["agent/young"]["clean"] and trees["agent/young"]["age_hours"] == 23
        assert trees["agent/missing"]["age_hours"] is None and not trees["agent/missing"]["clean"]
        for branch in ("agent/locked", "agent/reserved"):
            tree = trees[branch]
            assert tree["merged"] and tree["clean"] and tree["age_hours"] == 24, tree
            assert tree["safe_to_remove"] is False and "locked" in tree["message"] and "cleanup" not in tree, tree
        for branch, tree in trees.items():
            assert tree["safe_to_remove"] == ("cleanup" in tree) == (branch == "agent/done"), tree
        docs = extra["docs_health"]
        assert [w["path"] for w in docs[:4]] == [
            ".agents/skills/x/SKILL.md", "REVIEW.md", "docs/lost.md", "scripts/absent.py"], docs
        assert docs[4:-2] == [
            {"path": "AGENTS.md", "message": "2 unresolved <FILL placeholders"},
            {"path": "docs/architecture/invariants.md", "message": "3 unresolved <FILL placeholders"},
            {"path": "LESSONS.md:5", "message": "malformed active lesson"},
            {"path": "LESSONS.md:7", "message": "Seen: 3x"},
        ], docs
        out = run("--today", "2024-03-01", "--candidates", cwd=root)
        assert b"[INFO] candidates (4)" in out and out.count(b"git worktree remove") == 1
        assert out.count(b"worktree locked") == 2
        assert snapshot(base) == before, "keel-check --candidates changed files or Git metadata"
        print("[OK] keel-check e2e: all four checks, CRLF, dates, strict exits and read-only checks passed.")
        if len(commands) == 2:
            print("[OK] keel-check.py and keel-check.mjs JSON and text output match.")


def main() -> int:
    # Keep inherited Git hook variables from redirecting fixture writes to the caller's repository.
    for key in subprocess.check_output(["git", "rev-parse", "--local-env-vars"], text=True).splitlines():
        os.environ.pop(key, None)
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
    run_keel_init_e2e()
    run_keel_check_e2e()
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
