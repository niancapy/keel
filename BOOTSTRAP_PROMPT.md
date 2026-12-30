# BOOTSTRAP_PROMPT.md（Orca 特化版 AI 研发脚手架 5 步初始化 SOP）

> 将本文件发给任意 Coding Agent，即可为目标仓库完成**冷启动极瘦、痛点驱动、无损增量**的 AI 研发脚手架初始化或升级。

## 初始化铁律（执行前必读）
- **严守约束金字塔**：先探查目标仓库现有的 Linter、Formatter、Typecheck 与 CI 配置；凡是已有工具能自动拦截的规范，**不要重复写入** `AGENTS.md` 或 `LESSONS.md`。
- **严控 `AGENTS.md` 体积**：生成后的目标项目 `AGENTS.md` 必须保持精简（**硬上限 ≤ 60 行**），只填真实可运行的构建/检查/测试命令、不可妥协的红线与按需文档索引。
- **文件名约定按需裁剪**：`AGENTS.md` 中的 `*.hot.*` / `*.contract.*` / `*.gen.*` 仅保留当前项目真实存在或明确需要的后缀，没有的直接删掉，不留空模板噪音。
- **不碰业务代码**：初始化与升级过程严禁修改业务源码，严禁自动 `git commit` 或 `git push`。

---

## 第 1 步：只读探查目标仓库
1. 检查语言栈、包管理器、构建/Lint/Typecheck/测试命令（`package.json`、`Cargo.toml`、`pyproject.toml`、`Makefile`、`.github/workflows/` 等）。
2. 检查是否已有 `AGENTS.md`、`CLAUDE.md`、`GEMINI.md`、`LICENSE`、`LESSONS.md`、`REVIEW.md` 或 `docs/` 结构，判断当前属于**全新初始化**还是**无损增量升级**。
   - **入口收口与清除 `CLAUDE.md`**：全仓统一仅以 `AGENTS.md` 作为入口，**禁止保留 `CLAUDE.md`**；若目标仓库已存在 `CLAUDE.md` 或 `GEMINI.md`，将其有效规则合并入 `AGENTS.md` 后**删除 `CLAUDE.md`**（`GEMINI.md` 同步删除或改为薄指针），并清理仓内对 `CLAUDE.md` 的冗余引用。
3. 若为存量老项目，执行 `git log -n 40 --oneline`（或近 60 天提交），识别高频修复/返工领域作为 `LESSONS.md` 的真实冷启动素材；同时检查历史静态检查是否全绿，若存在历史红灯，准备增量检查命令（如仅检查变更文件）。

## 第 2 步：确定安装模式
- **精简版（默认）**：安装 `templates/` 下的核心文档、`LICENSE`（MITNC-1.1）、`docs/rules/orca-orchestration.md` 与 `.github/PULL_REQUEST_TEMPLATE.md`（跳过 `subsystems/README.md` 与 `optional/`）。
- **进阶模式**（仅当用户明确要求「启用进阶模式」或项目为大型/Monorepo 时启用）：
  - 额外安装 `templates/docs/architecture/subsystems/README.md`；
  - 按项目主栈从 `optional/scripts/` 中**二选一**复制 `rule-index.mjs` 或 `rule-index.py` 至 `scripts/`；
  - 复制 `optional/skills/compound-lessons/SKILL.md` 与 `optional/skills/repo-hygiene/SKILL.md` 至项目 Skills 目录（默认 `.agents/skills/`，若仓库已有规范目录则沿用），并在 `AGENTS.md`「按需查阅」显式列出两个 Skill 路径与收口/周期触发节点（防止放成静态文件被遗忘）。

## 第 3 步：填充与无损合并核心模板
- **`LICENSE`**：统一采用 `templates/LICENSE`（MITNC-1.1，`Copyright (c) 2026 Nian`），若仓库已有包清单（`package.json` / `pyproject.toml` / `Cargo.toml`）或 `README` 协议声明则同步更新。
- **`AGENTS.md`**：填入实测可用的运行环境、构建、静态检查与测试命令；裁剪不需要的文件名后缀；确保总行数 **≤ 60 行**。
- **`docs/architecture/invariants.md`**：
  - 从 `README`、构建脚本和 CI 配置中提取项目的**首要目标**与**量化护栏基线**（如当前全量测试耗时、构建耗时）；测不到的指标留 `<FILL>` 占位，禁止编造数字。
  - 架构不变量只写静态检查拦不住的唯一真源（SSOT）与依赖方向。
- **`docs/plans/TEMPLATE.md` & `REVIEW.md` & `docs/rules/test-standards.md`**：
  - 保留「前置实证与四选一裁决（`Adopt / Adapt / Reject / Ask`）」及「收尾回执 + 候选错题」区块；
  - 保留 `REVIEW.md` 中的 AI Slop 与废话注释专项检查；
  - 结合项目语言调整 `test-standards.md` 示例。
- **`LESSONS.md`**：全新项目保持空活跃区；老项目仅从近 60 天真实修复记录中提炼 ≤ 5 条高频痛点（严禁编造）。
- **增量升级瘦身动作**：保留用户已定制的红线与架构说明；若扫描发现已有 `AGENTS.md` / `LESSONS.md` 中存在已被 Linter 覆盖的条目或旧模型遗留的保姆式提醒，**不要静默删除**，列入第 5 步的「建议下沉/清理清单」交由用户确认。

## 第 4 步：实跑验证与清理
1. 验证 `AGENTS.md` 行数 ≤ 60 行，且文中引用的所有路径与命令均真实存在。
2. 若启用了进阶模式，运行一次 `rule-index write` 与 `rule-index check` 确认路由脚本可用。
3. 若本启动包是通过临时目录克隆的，清理临时目录。

## 第 5 步：输出初始化/升级汇报
简明汇报以下内容：
1. 新增 / 更新 / 跳过的文件清单与关键差异；
2. 探测到的真实校验命令与仍需人工补填的 `<FILL>` 项；
3. （若为增量升级）建议下沉为 Lint 或清理淘汰的过时规则清单；
4. **可选环境自检提示（仅提醒，严禁自动修改用户全局配置）**：
   - **历史留存**：建议检查常用 Coding Agent 的本地配置，将历史会话保留期设为 **≥ 6 个月**，便于后续提取真实高频错题与耗时基线。
   - **实时文档（MCP）**：若项目强依赖快速迭代的外部 SDK/框架，建议为 Agent 接入对应官方文档 MCP，避免过时 API 幻觉。
   - **优先收紧静态检查**：若当前项目尚未开启严格 Typecheck 或 Linter，建议优先补齐；把防返工成本花在 0-Token 的机器检查上，比堆叠提示词更省额度。
