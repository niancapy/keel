#!/usr/bin/env node
/** Read-only checks for worktrees, receipts, architecture and project docs. */
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import { sep } from "node:path";
import { parseArgs } from "node:util";

const INVARIANTS = "docs/architecture/invariants.md";
const LESSON = /^\s*-\s+(?:(?:\[P0\]\s*)?\[Seen:\s*([0-9]+)[x×]\s*\|\s*([0-9]{4}-[0-9]{2}-[0-9]{2})\]|(?:\*\*[^*]+\*\*[：:]\s*)?Seen:?\s*([0-9]+)[x×]\s*\((?:[0-9]{4}-[0-9]{2}-[0-9]{2}\s*[,，、]\s*)*([0-9]{4}-[0-9]{2}-[0-9]{2})\))/;
const KNOWN_DIRS = new Set([
  "apps", "bin", "cmd", "config", "configs", "crates", "docs", "etc",
  "examples", "internal", "lib", "optional", "packages", "pkg", "scripts",
  "src", "templates", "test", "tests", "tools",
]);
const KNOWN_FILES = new Set([
  "CODEOWNERS", "Dockerfile", "Justfile", "LICENSE", "Makefile", "README",
]);
const compare = (a, b) => Buffer.compare(Buffer.from(a), Buffer.from(b));

function git(args, probe = false) {
  const result = spawnSync("git", ["--no-optional-locks", "-c", "core.fsmonitor=false", ...args], {
    encoding: "utf8", maxBuffer: Infinity, env: { ...process.env, GIT_NO_LAZY_FETCH: "1" },
  });
  if (probe && result.error?.code === "ENOENT") return undefined;
  if (result.error) throw result.error;
  if (probe && result.status === 1) return null;
  if (result.status !== 0) throw new Error(result.stderr || "Git failed");
  return result.stdout;
}

function read(file) {
  return fs.statSync(file, { throwIfNoEntry: false })?.isFile()
    ? fs.readFileSync(file, "utf8").replace(/\r\n?/g, "\n") : "";
}

function checkWorktrees(items, now) {
  // The first porcelain record is the main worktree, even from a linked checkout.
  const records = git(["worktree", "list", "--porcelain", "-z"]).split("\0\0");
  for (const record of records.slice(1)) {
    const fields = Object.fromEntries(record.split("\0").map(f => {
      const i = f.indexOf(" ");
      return i < 0 ? [f, ""] : [f.slice(0, i), f.slice(i + 1)];
    }));
    const path = (fields.worktree || "").replaceAll(sep, "/");
    const branch = (fields.branch || "").replace(/^refs\/heads\//, "");
    if (!branch.startsWith("agent/") && !path.includes("/agent/")) continue;
    const merged = /[1-9a-f]/.test(fields.HEAD || "")
      && git(["merge-base", "--is-ancestor", fields.HEAD, "HEAD"], true) !== null;
    let clean = false, age = null;
    if (!("prunable" in fields) && fs.lstatSync(path, { throwIfNoEntry: false })?.isDirectory()
        && fs.statSync(path + "/.git", { throwIfNoEntry: false })?.isFile()) {
      try {
        const stamp = git(["-C", path, "log", "-1", "--no-show-signature", "--format=%ct"]).trim();
        clean = !git(["-C", path, "status", "--porcelain", "--untracked-files=normal"]);
        if (/^-?[0-9]+$/.test(stamp)) age = Math.floor((now / 1000 - Number(stamp)) / 3600);
        else clean = false;
      } catch {
        clean = false;
      }
    }
    const reasons = merged ? [] : ["not merged into HEAD"];
    if ("locked" in fields) reasons.push("worktree locked");
    if (age === null) reasons.push("worktree unavailable");
    else {
      if (!clean) reasons.push("dirty worktree");
      if (age < 24) reasons.push("last commit less than 24 hours ago");
    }
    const safe = reasons.length === 0;
    const item = { path, branch, merged, clean, age_hours: age, safe_to_remove: safe,
      message: reasons.join(", ") || "merged, clean and at least 24 hours old" };
    if (safe) {
      item.cleanup = ["git", "worktree", "remove", "--", path];
    }
    items.push(item);
  }
}

function checkHistory(report, window) {
  const fixes = new Map(), unlisted = new Set();
  const invariants = read(INVARIANTS);
  const last = fs.statSync(INVARIANTS, { throwIfNoEntry: false })?.isFile()
    ? git(["log", "-1", "--no-show-signature", "--format=%H", "--", INVARIANTS]).trim() : "";
  let touches = 0;
  // A double NUL separates commits. Single NULs delimit unquoted paths.
  const log = git(["log", "-n", String(window), "--format=%x00%H %s", "--no-show-signature",
    "--name-only", "--no-renames", "-z"]);
  for (const record of log.slice(1).split("\0\0")) {
    const [header, ...files] = record.replace("\0\n", "\0").split("\0");
    const [commit, subject = ""] = header.split(" ", 2);
    if (subject.startsWith("fix:") || subject.startsWith("fix(")) {
      const modules = new Set(files.filter(f => f.includes("/")).map(f => f.split("/", 1)[0]));
      for (const name of modules) fixes.set(name, (fixes.get(name) || 0) + 1);
    }
    if (last && commit !== last) {
      const missing = files
        .filter(f => f.includes("/") && !/^(\.|docs\/|tests\/|assets\/)/.test(f) && !/\.(md|txt|rst)$/.test(f))
        .map(f => f.split("/", 1)[0])
        .filter(name => !invariants.includes(name));
      if (missing.length) touches++;
      for (const name of missing) unlisted.add(name);
    }
  }
  for (const name of [...fixes.keys()].sort(compare)) {
    const count = fixes.get(name);
    if (count >= 3) report.receipts_and_fixes.push({ path: name, message: count + " fix commits" });
  }

  if (!last) return;
  const drift = report.invariants_drift;
  const added = git(["diff", "--name-only", "--no-renames", "--diff-filter=A", "-z", last, "HEAD",
    "--", ":(glob)docs/architecture/subsystems/*.md"]);
  for (const path of added.split("\0").sort(compare)) {
    if (path && !path.endsWith("/README.md")) {
      drift.push({ path, message: "subsystem added since last invariants.md update" });
    }
  }
  if (touches >= window) {
    const names = [...unlisted].sort(compare).join(", ");
    drift.push({ path: INVARIANTS, message: touches + " commits touched unlisted directories: " + names });
  }
}

function validDate(stamp) {
  return /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(stamp) && !stamp.startsWith("0000")
    && Number.isFinite(Date.parse(stamp)) && new Date(stamp).toISOString().slice(0, 10) === stamp;
}

function checkDocs(items, today) {
  const agents = read("AGENTS.md");
  const lines = agents.split("\n").length - Number(agents.endsWith("\n") || !agents);
  const chars = [...agents].length;
  if (lines > 60) items.push({ path: "AGENTS.md", message: lines + " lines exceed 60" });
  if (chars > 2000) {
    const limit = chars > 3000 ? "hard limit 3000" : "soft limit 2000";
    items.push({ path: "AGENTS.md", message: chars + " characters exceed " + limit });
  }

  const rawRefs = [...agents.matchAll(/`([^`\n]+)`/g)].map(m => m[1]);
  const explicit = new Set(rawRefs.filter(p => p.startsWith("./")).map(p => p.slice(2)));
  const refs = new Set(rawRefs.map(p => p.replace(/^\.\//, "")));
  for (const path of [...refs].sort(compare)) {
    if (/[\s*?<>[\]{}$|:\\#=]/.test(path) || path.split("/").includes("..") || /^[/~\-]/.test(path)
        || path.includes("...") || path.includes("…")) continue;
    if (["agent/", ".keel/receipts/", "CI/CD"].includes(path) || /^[TP][0-9](\/[TP][0-9])+$/.test(path)) continue;
    if (!path.includes("/") && ![
      "AGENTS.md", "LESSONS.md", "REVIEW.md", "LICENSE", "README.md", "CLAUDE.md", "GEMINI.md",
      "CHANGELOG.md", "CONTRIBUTING.md", "package.json", "pyproject.toml", "Cargo.toml", "Makefile",
    ].includes(path)) continue;
    if (path.includes("/") && !explicit.has(path) && !path.endsWith("/")) {
      const parts = path.split("/");
      if (parts.length === 2 && !path.includes(".")
          && !KNOWN_DIRS.has(parts[0].toLowerCase())
          && !KNOWN_FILES.has(parts[1])
          && !fs.statSync(parts[0], { throwIfNoEntry: false })?.isDirectory()) {
        continue;
      }
    }
    const exists = path.endsWith("/")
      ? fs.statSync(path.slice(0, -1), { throwIfNoEntry: false })?.isDirectory()
      : fs.existsSync(path);
    if (!exists) items.push({ path, message: "missing path referenced in AGENTS.md" });
  }
  for (const [path, text] of [["AGENTS.md", agents], [INVARIANTS, read(INVARIANTS)]]) {
    const count = text.split("<FILL").length - 1;
    if (count) items.push({ path, message: count + " unresolved <FILL placeholders" });
  }

  // Headerless legacy lists support Seen checks, but have no explicit section to validate.
  let active = null, count = 0;
  let blockLine = null, blockSeen = false, blockP0 = false;
  const closeBlock = () => {
    if (blockLine !== null && !blockSeen) {
      items.push({ path: "LESSONS.md:" + blockLine, message: "malformed active lesson" });
    }
    blockLine = null;
    blockSeen = false;
    blockP0 = false;
  };
  for (const [index, line] of read("LESSONS.md").split("\n").entries()) {
    if (/^#{1,2} /.test(line)) {
      closeBlock();
      active = line.trim() === "## 活跃条目";
      continue;
    }
    if (active && line.startsWith("### ")) {
      closeBlock();
      blockLine = index + 1;
      blockSeen = false;
      blockP0 = line.includes("[P0]");
      continue;
    }
    if (active === false || !/^-(?:\s|$)/.test(line)) continue;
    const match = line.match(LESSON);
    if (!match) {
      if (active && blockLine === null) {
        items.push({ path: "LESSONS.md:" + (index + 1), message: "malformed active lesson" });
      }
      continue;
    }
    if (blockLine !== null) blockSeen = true;
    count++;
    const seen = match[1] || match[3];
    const stamp = match[2] || match[4];
    const reasons = [];
    if (Number(seen) >= 3) reasons.push("Seen: " + seen + "x");
    if (line.includes("[P0]") || blockP0) reasons.push("[P0]");
    if (!validDate(stamp)) reasons.push("invalid date " + stamp);
    else if (Date.parse(today) - Date.parse(stamp) > 60 * 86400000) {
      reasons.push("last triggered " + stamp + " (>60 days)");
    }
    if (reasons.length) items.push({ path: "LESSONS.md:" + (index + 1), message: reasons.join(", ") });
  }
  closeBlock();
  if (count >= 18) items.push({ path: "LESSONS.md", message: count + "/20 active lessons" });
}

function markdownFiles(dir) {
  if (fs.lstatSync(dir.split("/")[0], { throwIfNoEntry: false })?.isSymbolicLink()
      || !fs.lstatSync(dir, { throwIfNoEntry: false })?.isDirectory()) return [];
  return fs.readdirSync(dir, { withFileTypes: true })
    .filter(e => e.isFile() && e.name.endsWith(".md")).map(e => dir + "/" + e.name).sort(compare);
}

function collectCandidates(path, items) {
  if (path.endsWith("/TEMPLATE.md")) return;
  let active = false, current = null;
  for (const [index, raw] of read(path).split("\n").entries()) {
    let line = raw.trim();
    const field = line.match(/^(?:[-*+]\s+|#{1,6}\s+)?(?:\*\*)?候选错题(?:\*\*)?\s*(?:[:：](?:\*\*)?\s*|$)/);
    if (field) {
      active = true;
      current = null;
      line = line.slice(field[0].length).trim();
    } else if (!active) continue;
    else if (/^(?:#|---|(?:[-*+]\s+)?(?:\*\*[^*]+(?:\*\*\s*[:：]|[:：]\*\*)|(?:实跑验证|冻结接口|验证结果)\s*[:：]))/.test(line)) {
      active = false;
      continue;
    }
    const bullet = line.match(/^([-*+]|[0-9]+[.)])\s+/);
    if (bullet) line = line.slice(bullet[0].length).trim();
    if (!line || line.startsWith("<!--")) continue;
    if (current && !bullet && raw === raw.trimStart()) {
      active = false;
      continue;
    }
    const value = line.replace(/^[`* 。.（）()]+|[`* 。.（）()]+$/g, "");
    if (["", "-", "无", "暂无", "无错题", "none", "n/a", "待填", "待补充", "…", "tbd"].includes(value.toLowerCase())
        || value.includes("<FILL")
        || /^(?:无\s*[/／]|<[^>]*>$|无[（(])/.test(value)) {
      if (field) active = false;
      current = null;
      continue;
    }
    if (current && !bullet) current.text += " " + line;
    else {
      current = { path, line: index + 1, text: line };
      items.push(current);
    }
  }
}

function check(window, now, candidates) {
  const report = { worktrees: [], receipts_and_fixes: [], invariants_drift: [], docs_health: [] };
  const receipts = markdownFiles(".keel/receipts");
  for (const path of receipts) {
    report.receipts_and_fixes.push({ path, message: "unconsumed receipt" });
  }
  if (candidates) {
    report.candidates = [];
    for (const path of [...receipts, ...markdownFiles("docs/plans")]) collectCandidates(path, report.candidates);
  }
  const docs = report.docs_health;
  checkDocs(docs, new Date(now).toISOString().slice(0, 10));
  if (!fs.existsSync(".git")) return report;
  const head = git(["rev-parse", "--verify", "--quiet", "HEAD"], true);
  if (head === undefined) return report;
  if (head) {
    checkWorktrees(report.worktrees, now);
    checkHistory(report, window);
  }
  const status = git(["status", "--porcelain", "-z", "--untracked-files=all", "--no-renames", "--", "*.contract.*"]);
  const paths = status.split("\0").filter(Boolean).map(entry => entry.slice(3));
  for (const path of paths.sort(compare)) {
    if (path.split("/").pop().includes(".contract.")) {
      docs.push({ path, message: "commit and freeze contract before parallel dispatch" });
    }
  }
  return report;
}

function main() {
  const { values } = parseArgs({ options: {
    root: { type: "string", default: "." },
    strict: { type: "boolean" },
    json: { type: "boolean" },
    commits: { type: "string", default: "20" },
    today: { type: "string" },
    candidates: { type: "boolean" },
    help: { type: "boolean", short: "h" },
  } });
  if (values.help) {
    console.log("Usage: keel-check.mjs [--root DIR] [--strict] [--json] [--commits N] [--today YYYY-MM-DD] [--candidates]");
    return;
  }
  const window = Number(values.commits);
  if (!/^[0-9]+$/.test(values.commits) || window < 1 || window > 2147483647) {
    throw new Error("--commits requires a positive integer up to 2147483647");
  }
  if (values.today !== undefined && !validDate(values.today)) throw new Error("--today requires YYYY-MM-DD");
  process.chdir(values.root);
  const report = check(window, values.today ? Date.parse(values.today) : Date.now(), values.candidates);
  if (values.json) console.log(JSON.stringify(report, null, 2));
  let warnings = 0;
  for (const [group, items] of Object.entries(report)) {
    if (group === "candidates") {
      if (!values.json) {
        console.log("[INFO] candidates (" + items.length + ")");
        for (const item of items) console.log("  " + item.path + ":" + item.line + ": " + item.text);
      }
      continue;
    }
    for (const item of items) {
      const warn = item.merged !== false;
      if (warn) warnings++;
      if (!values.json) {
        console.log(warn ? "[WARN]" : "[INFO]", group, item.path + ":", item.message);
        if (item.cleanup) console.log("  git worktree remove -- '" + item.path.replaceAll("'", "'\\''") + "'");
      }
    }
  }
  if (!values.json) console.log(warnings + " warning(s)");
  if (values.strict && warnings) process.exitCode = 1;
}

try {
  main();
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
