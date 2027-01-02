#!/usr/bin/env python3
"""Inspect a project or install the selected Keel templates without overwriting files."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INVARIANTS = "docs/architecture/invariants.md"
BASE = ("LICENSE", "AGENTS.md", "LESSONS.md", "REVIEW.md", INVARIANTS,
        "docs/plans/TEMPLATE.md", "docs/rules/test-standards.md", ".github/PULL_REQUEST_TEMPLATE.md")
SUBSYSTEMS = "docs/architecture/subsystems/README.md"
SCRIPTS = {1: "rule-index", 5: "keel-check"}
SKILLS = {2: ("compound-lessons", "合入后复盘"), 3: ("repo-hygiene", "仓库维护"), 4: ("task-dispatch", "任务分级与派发")}
SKILL_DIRS = (".agents/skills", ".claude/skills", ".gemini/skills", ".codex/skills", ".github/skills", "skills")
ALL = [1, 2, 3, 4, 5]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() and not path.is_symlink() else ""


def find_skills_dir(root: Path, agents: str) -> str:
    for ref in re.findall(r"`([^`\n]+/[^/`\n]+/SKILL\.md)`", agents):
        path = Path(ref)
        if (len(path.parts) >= 3 and not path.is_absolute() and ".." not in path.parts and (root / path).is_file()
                and (root / path).resolve().is_relative_to(root)):
            return path.parent.parent.as_posix()
    return next((p for p in SKILL_DIRS if (root / p).is_dir()), SKILL_DIRS[0])


def fix_hotspots(root: Path) -> list:
    if not (root / ".git").exists() or not shutil.which("git"):
        return []
    cmd = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false"]
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1")
    if subprocess.run(cmd + ["rev-parse", "--verify", "--quiet", "HEAD"], cwd=root, env=env,
                      stdout=subprocess.DEVNULL).returncode:
        return []
    log = subprocess.check_output(cmd + ["log", "-40", "--format=%x00%H %s", "--no-show-signature",
                                        "--name-only", "--no-renames", "-z"], cwd=root, env=env)
    counts = Counter()
    for record in log.decode("utf-8", "replace").split("\0\0"):
        header, _, paths = record.lstrip("\0").partition("\0\n")
        if re.match(r"^[0-9a-f]+ fix(?:\([^)]+\))?:", header):
            counts.update({f.split("/", 1)[0] for f in paths.split("\0") if "/" in f})
    return [{"path": name, "count": counts[name]} for name in sorted(counts, key=lambda k: (-counts[k], k))
            if counts[name] >= 3]


def probe(root: Path) -> dict:
    names = {p.name for p in root.iterdir()}
    existing = {name: name in names for name in
                ("AGENTS.md", "CLAUDE.md", "GEMINI.md", "LESSONS.md", "REVIEW.md", "LICENSE", "docs")}
    agents = read(root / "AGENTS.md")
    marker = re.search(r"<!--\s*keel-template:\s*(\S+?)\s*-->", agents)
    upgrade = any(existing[k] for k in ("AGENTS.md", "LESSONS.md", "REVIEW.md")) or (root / INVARIANTS).is_file()
    try:
        package = json.loads(read(root / "package.json") or "{}")
    except ValueError:
        package = {}
    if not isinstance(package, dict):
        package = {}
    cargo, python = read(root / "Cargo.toml"), read(root / "pyproject.toml")
    manifests = {
        "JavaScript": ("package.json",), "TypeScript": ("tsconfig.json",),
        "Python": ("pyproject.toml", "requirements.txt", "setup.py", "Pipfile"),
        "Rust": ("Cargo.toml",), "Go": ("go.mod", "go.work"), "Java": ("pom.xml", "build.gradle", "build.gradle.kts"),
        "Ruby": ("Gemfile",), "C/C++": ("CMakeLists.txt",), "Swift": ("Package.swift",), "Makefile": ("Makefile",),
    }
    stack = [key for key, files in manifests.items() if names.intersection(files)]
    managers = {"pnpm": "pnpm-lock.yaml", "yarn": "yarn.lock", "bun": "bun.lock", "npm": "package-lock.json",
                "uv": "uv.lock", "poetry": "poetry.lock", "pip": "requirements.txt", "pipenv": "Pipfile",
                "cargo": "Cargo.toml", "go": "go.mod", "maven": "pom.xml", "gradle": "build.gradle",
                "bundler": "Gemfile"}
    tools = [key for key, file in managers.items() if file in names]
    if "bun.lockb" in names and "bun" not in tools:
        tools.append("bun")
    if "[tool.poetry" in python and "poetry" not in tools:
        tools.append("poetry")
    declared = str(package.get("packageManager", "")).split("@")[0]
    pm = declared if declared in ("pnpm", "yarn", "bun", "npm") else next(
        (k for k in tools if k in ("pnpm", "yarn", "bun", "npm")), "npm")
    commands = {}
    scripts = package.get("scripts", {})
    if "package.json" in names:
        if pm not in tools:
            tools.insert(0, pm)
        if isinstance(scripts, dict):
            for key in ("build", "lint", "typecheck", "test"):
                if key in scripts:
                    commands[key] = f"{pm} run {key}"
    if "Rust" in stack:
        commands.update(build="cargo build", lint="cargo clippy", test="cargo test")
    if "Go" in stack:
        commands.update(build="go build ./...", test="go test ./...")
    if "pytest" in python or "pytest.ini" in names:
        commands["test"] = "python3 -m pytest"
    for target in re.findall(r"^(build|lint|typecheck|test|check)[ \t]*:(?!=)", read(root / "Makefile"), re.M):
        commands[target] = f"make {target}"
    ci = [p for p in (".github/workflows", ".gitlab-ci.yml", ".circleci/config.yml", "Jenkinsfile", ".travis.yml")
          if (root / p).exists()]
    lint = sorted(p for p in names if p.startswith((".eslintrc", "eslint.config.", "biome.", ".ruff.toml",
                                                   "ruff.toml", ".flake8", ".golangci.", "clippy.toml")))
    lint += [key for key in ("ruff", "flake8", "pylint", "mypy") if f"[tool.{key}" in python]
    dependencies = package.get("devDependencies", {})
    if isinstance(dependencies, dict):
        lint += [key for key in ("eslint", "@biomejs/biome", "oxlint") if key in dependencies]
    if "lint" in commands:
        lint.append(commands["lint"])

    mono = bool(package.get("workspaces") or "[workspace]" in cargo or
                names.intersection(("pnpm-workspace.yaml", "lerna.json", "nx.json", "turbo.json", "go.work",
                                    "packages", "apps")))
    ignore = {".git", "node_modules", ".venv", "venv", "target", "dist", "build", "vendor", "__pycache__"}
    count, extensions = 0, set()
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ignore and Path(folder) / d != ROOT]
        count += len(files)
        extensions.update(os.path.splitext(f)[1] for f in files)
    if mono or count >= 500:
        size, recommended = "monorepo" if mono else "large", ALL
    elif count <= 5 and not stack:
        size, recommended = "tiny", []
    else:
        size, recommended = "regular", [2, 4]
    if not stack or stack == ["Makefile"]:
        languages = {"Python": (".py",), "JavaScript": (".js", ".mjs", ".jsx"), "TypeScript": (".ts", ".tsx"),
                     "Rust": (".rs",), "Go": (".go",), "Java": (".java",), "C/C++": (".c", ".cpp")}
        stack.extend(key for key, suffixes in languages.items() if extensions.intersection(suffixes))
    return {
        "mode": "upgrade" if upgrade else "init", "stack": stack, "package_managers": tools, "ci": ci,
        "lint": lint, "commands": commands, "existing": existing, "keel_template": marker[1] if marker else None,
        "skills_dir": find_skills_dir(root, agents),
        "size": size, "file_count": count, "recommended_packs": recommended,
        "fix_hotspots": fix_hotspots(root),
    }


def parse_packs(value: str) -> list[int]:
    if value in ("none", "all"):
        return [] if value == "none" else ALL
    parts = value.split(",")
    if not re.fullmatch(r"[1-5](,[1-5])*", value) or len(set(parts)) != len(parts):
        raise argparse.ArgumentTypeError("expected none, all or distinct pack numbers 1-5 separated by commas")
    return sorted(map(int, parts))


def create_file(root: Path, rel: Path, data: bytes) -> None:
    if os.open not in os.supports_dir_fd:
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.parent.resolve() != dest.parent:
            raise ValueError(f"unsafe destination: {rel}")
        with dest.open("xb") as file:
            file.write(data)
        return

    # Pin each parent so a symlink swap after preflight cannot redirect writes.
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parent = os.open(root, flags)
    try:
        for part in rel.parts[:-1]:
            try:
                os.mkdir(part, dir_fd=parent)
            except FileExistsError:
                pass
            child = os.open(part, flags, dir_fd=parent)
            os.close(parent)
            parent = child
        fd = os.open(rel.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644, dir_fd=parent)
        with os.fdopen(fd, "wb") as file:
            file.write(data)
    finally:
        os.close(parent)


def apply(root: Path, packs: list[int], runtime: str, skills_dir: str) -> dict:
    folder = Path(skills_dir)
    if (not folder.parts or re.search(r"[\\:`\x00-\x1f]", skills_dir) or folder.is_absolute()
            or any(p.lower() in ("..", ".git") for p in folder.parts)):
        raise ValueError("--skills-dir requires a relative directory inside the project")
    files = {p: ROOT / "templates" / p for p in BASE}
    if 1 in packs:
        files[SUBSYSTEMS] = ROOT / "templates" / SUBSYSTEMS
    commands, guidance = {}, []
    runner, ext = ("python3", "py") if runtime == "py" else ("node", "mjs")
    for number in packs:
        if number in SCRIPTS:
            name = SCRIPTS[number]
            rel = f"scripts/{name}.{ext}"
            files[rel] = ROOT / "optional" / rel
            commands[name] = f"{runner} {rel}"
        else:
            name, trigger = SKILLS[number]
            rel = (folder / name / "SKILL.md").as_posix()
            files[rel] = ROOT / "optional/skills" / name / "SKILL.md"
            guidance.append(f"- {trigger}：`{rel}`")

    # Validate the whole plan before creating even the first directory.
    pending, skipped, replacements = {}, [], {}
    targets = {p.casefold() for p in files}
    for rel, source in files.items():
        dest = root / rel
        for parent in reversed(Path(rel).parents):
            path = root / parent
            if path.is_symlink() or parent.as_posix().casefold() in targets or (path.exists() and not path.is_dir()):
                raise ValueError(f"unsafe destination directory: {parent}")
        if dest.is_symlink() or (dest.exists() and not dest.is_file()):
            raise ValueError(f"unsafe destination: {rel}")
        if dest.exists():
            skipped.append(rel)
            continue
        data = source.read_bytes()
        if rel in ("AGENTS.md", SUBSYSTEMS):
            text = data.decode()
            if rel == "AGENTS.md":
                if 1 not in packs:
                    text = "".join(line for line in text.splitlines(True) if "`rule-index " not in line)
                if 5 not in packs:
                    text = text.replace("运行 `keel-check`，", "")
                replacements[rel] = {**{name: commands.get(name) for name in SCRIPTS.values()}, "skills": guidance}
            else:
                replacements[rel] = {"rule-index": commands["rule-index"]}
            for name, command in commands.items():
                text = text.replace("`" + name, "`" + command)
            if rel == "AGENTS.md" and guidance:
                text = text.rstrip() + "\n" + "\n".join(guidance) + "\n"
            data = text.encode()
        pending[rel] = data

    for rel, data in pending.items():
        create_file(root, Path(rel), data)
    return {"created": list(pending), "skipped": skipped, "replacements": replacements}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)
    for action, help_text in (("probe", "read project metadata and suggest packs"),
                              ("apply", "install missing files only")):
        cmd = sub.add_parser(action, help=help_text, allow_abbrev=False)
        cmd.add_argument("--root", required=True, metavar="DIR", help="existing project root")
        cmd.add_argument("--json", action="store_true", help="print compact JSON")
        if action == "apply":
            cmd.add_argument("--packs", required=True, type=parse_packs, help="none, all or comma-separated 1-5")
            cmd.add_argument("--runtime", required=True, choices=("py", "node"))
            cmd.add_argument("--skills-dir", default=SKILL_DIRS[0], metavar="REL", help="default: .agents/skills")
    args = parser.parse_args()
    root = Path(args.root)
    if not args.root or not root.is_dir() or root.is_symlink():
        parser.error("--root requires an existing directory, not a symlink")
    try:
        root = root.resolve()
        result = probe(root) if args.action == "probe" else apply(root, args.packs, args.runtime, args.skills_dir)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    elif args.action == "probe":
        packs = ",".join(map(str, result["recommended_packs"])) or "none"
        version = result["keel_template"] or "-"
        print(f"{result['mode']} | {result['size']} ({result['file_count']} files) | packs: {packs}")
        print(f"keel-template: {version} | skills: {result['skills_dir']}")
        for key in ("stack", "package_managers", "ci", "lint"):
            if result[key]:
                print(f"{key}: {', '.join(result[key])}")
        if result["commands"]:
            print("commands: " + ", ".join(result["commands"].values()))
        present = [p for p, exists in result["existing"].items() if exists]
        if present:
            print("existing: " + ", ".join(present))
        if result["fix_hotspots"]:
            print("fixes: " + ", ".join(f"{i['path']} ({i['count']})" for i in result["fix_hotspots"]))
    else:
        for key in ("created", "skipped"):
            print(f"{key} ({len(result[key])}): {', '.join(result[key]) or '-'}")
        for path, changes in result["replacements"].items():
            summary = [value or f"omit {key}" for key, value in changes.items() if key != "skills"]
            if "skills" in changes:
                summary.append(f"{len(changes['skills'])} skills")
            print(f"{path}: {', '.join(summary)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
