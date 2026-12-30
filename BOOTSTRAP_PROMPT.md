# BOOTSTRAP_PROMPT.md

按以下步骤为当前仓库初始化或增量升级 Keel 脚手架。

## 基本原则
- 已有 Linter、Formatter、Typecheck 或 CI 能自动检查的规则，不重复写进 `AGENTS.md` 或 `LESSONS.md`。
- 不修改业务代码，不自动 `git commit` 或 `git push`。
- `AGENTS.md` 中 `*.hot.*` / `*.contract.*` / `*.gen.*` 仅保留当前项目真实用到的后缀，其余直接删掉。

---

## 第 1 步：只读探查目标仓库
1. 检查语言栈、包管理器与现有的构建、Lint、Typecheck、测试命令（如 `package.json`、`Cargo.toml`、`pyproject.toml`、`Makefile`、`.github/workflows/`）。
2. 检查是否已有 `AGENTS.md`、`CLAUDE.md`、`GEMINI.md`、`LICENSE`、`LESSONS.md`、`REVIEW.md` 或 `docs/`，判断本次是全新初始化还是增量升级，并记录已有的 `CLAUDE.md` / `GEMINI.md` 供第 3 步合并与清理。
3. 存量项目查看近 60 天（或最近 40 条）提交（如 `git log -n 40 --oneline`），提取高频修复领域作为 `LESSONS.md` 的初始素材；若历史静态检查存在红灯，准备仅检查变更文件的增量命令。

## 第 2 步：确定安装组合

安装由「默认底座 + 4 个可选包」组成：
- **默认底座（必装）**：`templates/` 下的 `LICENSE`（MITNC-1.1）、`AGENTS.md`、`LESSONS.md`、`REVIEW.md`、`docs/architecture/invariants.md`、`docs/plans/TEMPLATE.md`、`docs/rules/test-standards.md`、`.github/PULL_REQUEST_TEMPLATE.md`。
- **可选包（`optional/`）**：
  1. `rule-index`：按主语言栈二选一复制 `optional/scripts/rule-index.mjs` 或 `rule-index.py` 到 `scripts/`，并安装 `templates/docs/architecture/subsystems/README.md`。
  2. `compound-lessons`：复制 `optional/skills/compound-lessons/SKILL.md` 到项目 Skills 目录（默认 `.agents/skills/`，已有规范目录则沿用）。
  3. `repo-hygiene`：复制 `optional/skills/repo-hygiene/SKILL.md` 到项目 Skills 目录。
  4. `task-dispatch`：复制 `optional/skills/task-dispatch/SKILL.md` 到项目 Skills 目录。

### 选择方式（不追问多轮）
- **用户已指定模式**（如「只装底座」「全装」「底座 + task-dispatch」）：直接进入第 3 步（全装即底座 + 全部 4 个可选包）。
- **用户未指定模式**：先不写文件，根据第 1 步探测结果发 1 屏确认卡（大型/Monorepo 预选 1–4；常规项目预选 2、4；极小项目可全不选）：

  > **已探测仓库**：`<语言栈 / 规模 / 现有 Linter & CI / 新装或增量升级>`
  >
  > **默认底座**：上述 8 个基础模板文件（必装）
  >
  > **可选包（已按仓库情况预选）**：
  > - `[ ] 1. rule-index + subsystems`（规则路径路由与子系统索引）
  > - `[x] 2. compound-lessons`（错题收口与规则下沉）
  > - `[ ] 3. repo-hygiene`（周期维护与清理）
  > - `[x] 4. task-dispatch`（T0–T4 任务分流与并行调度）
  >
  > 回复 **`OK`** 按推荐安装，或回复 **`只装底座`** / **`全装`** / **`加 3`** / **`只要 4`** 调整。

  收到回复后立即进入第 3 步。

### 路由用法（包 1）
在仓库根目录运行 `rule-index write`，扫描 `docs/rules/**/*.md` 和 `docs/architecture/subsystems/**/*.md` 中的 `paths` 或 `applies_to` 生成 `docs/rules/INDEX.json`；`check` 校验索引一致性。仅使用默认 `--rules-dir` 时会扫描 `subsystems`，`for` 在 `INDEX.json` 存在时直接读取索引。
`rule-index for --diff [base-ref]` 默认查询暂存、未暂存及未跟踪文件（排除忽略项），指定基准时查询 `<base-ref>...HEAD`；两者均排除已删除文件，无变更时静默成功。

## 第 3 步：填充与合并模板
- **入口统一**：全仓以 `AGENTS.md` 为唯一入口，不保留 `CLAUDE.md`。若第 1 步发现已有 `CLAUDE.md` 或 `GEMINI.md`，将有效规则合并进 `AGENTS.md` 后删除 `CLAUDE.md`（`GEMINI.md` 删除或改为薄指针），并清理仓内对 `CLAUDE.md` 的引用。
- **可选 Skill**：保留 `<包名>/SKILL.md` 路径，在 `AGENTS.md` 中仅列已安装技能的路径与触发时机。
- **`LICENSE`**：使用 `templates/LICENSE`（MITNC-1.1，`Copyright (c) 2026 Nian`），若仓库已有 `package.json` / `pyproject.toml` / `Cargo.toml` 或 `README` 中的协议声明则同步更新。
- **`AGENTS.md`**：填入实测可用的环境、构建、静态检查与测试命令；删掉不用的文件名后缀；安装包 1 时将 `AGENTS.md`、`docs/architecture/subsystems/README.md` 中的 `rule-index` 替换为实际命令（`node scripts/rule-index.mjs` 或 `python3 scripts/rule-index.py`），未装包 1 时去掉路由命令。细则放到 `docs/architecture/invariants.md`，篇幅上限见第 4 步。
- **`docs/architecture/invariants.md`**：从 `README`、构建脚本和 CI 提取首要目标与基线指标（如全量测试/构建耗时）；测不到的留 `<FILL>`，不编造数字。架构不变量只写静态检查拦不住的唯一真源（SSOT）与依赖方向。
- **`docs/plans/TEMPLATE.md`、`REVIEW.md`、`docs/rules/test-standards.md`**：保留方案单的前置核对、四选一裁决（`Adopt / Adapt / Reject / Ask`）和收尾回执区块；结合项目语言调整 `test-standards.md` 示例。
- **`LESSONS.md`**：新项目留空；老项目从近 60 天（或最近 40 条）提交的真实修复记录中提炼 ≤ 5 条高频问题，不编造。
- **增量升级**：按 `CHANGELOG.md` 的「下游增量升级 Diff 检查清单」核对上游差异与本地覆盖，保留用户已定制的红线与架构说明，完成后核对并更新 `<!-- keel-template: v2.0 -->` 标记；若发现 `AGENTS.md` / `LESSONS.md` 中有已被 Linter 覆盖或已过时的条目，不静默删除，列到第 5 步交由用户确认。

## 第 4 步：验证与清理
1. 检查 `AGENTS.md` 满足总行数 ≤ 60 行、按 Unicode 字符计 ≤ 3000（建议 ≤ 2000，超过时提示），且文中引用的路径与命令均真实存在。
2. 若安装了包 1，运行实际路由命令（`node scripts/rule-index.mjs` 或 `python3 scripts/rule-index.py`）的 `write`、`check` 与 `for --diff` 确认可用。
3. 若本仓库是克隆到临时目录的，清理该临时目录。

## 第 5 步：汇报结果
简明列出：
1. 新增、更新、跳过的文件清单及关键差异；
2. 探测到的校验命令与仍需人工补填的 `<FILL>` 项；
3. （增量升级时）建议转为 Linter 规则或清理的过时条目。
