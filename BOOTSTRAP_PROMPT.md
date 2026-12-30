# BOOTSTRAP_PROMPT.md（Keel 5 步初始化 SOP）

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

精简模式 = 仅底座，进阶模式 = 底座 + 全 4 包。

## 第 2 步：确定安装组合（指定即直装 / 未指定则发 1 屏确认卡）

本脚手架采用 **「1 个默认底座 + 4 个独立可选包」** 结构：
- **默认底座（必装）**：`templates/` 下的 `LICENSE`（MITNC-1.1）与核心文档（`AGENTS.md`、`LESSONS.md`、`REVIEW.md`、`docs/architecture/invariants.md`、`docs/plans/TEMPLATE.md`、`docs/rules/test-standards.md`）+ `.github/PULL_REQUEST_TEMPLATE.md`。
- **4 个独立可选包（按需组合）**：
  1. `rule-index` 路由包：按项目主栈二选一复制 `optional/scripts/rule-index.mjs` 或 `rule-index.py` 至 `scripts/`，并安装 `templates/docs/architecture/subsystems/README.md`（大型/多模块项目推荐）。
  2. `compound-lessons`：复制 `optional/skills/compound-lessons/SKILL.md` 至项目 Skills 目录（默认 `.agents/skills/`，若仓库已有规范目录则沿用）。
  3. `repo-hygiene`：复制 `optional/skills/repo-hygiene/SKILL.md` 至项目 Skills 目录。
  4. `task-dispatch`：复制 `optional/skills/task-dispatch/SKILL.md` 至项目 Skills 目录。

### 决策分支（严格二选一，绝不多轮追问）
- **情况 A · 用户已在首句明确指定**（如「精简版 / 只装底座」「启用进阶模式 / 全装」「装底座 + task-dispatch」）：**直接跳过确认，立即进入第 3 步安装**。
  - 注：「进阶模式」等价于 **底座 + 全部 4 个可选包**。
- **情况 B · 用户未指定模式**：先不写文件，根据第 1 步静默探测结果，**只发送 1 屏带推荐默认勾选的确认卡**（大型/Monorepo 预勾选 1–4；常规项目预勾选 2 和 4；极小一次性项目可全不勾选），格式如下：
  > **已探测仓库**：`<语言栈 / 规模 / 现有 Linter & CI / 新装或增量升级>`
  >
  > **必装底座（精简版）**：`LICENSE`、`AGENTS.md`、`invariants.md`、`LESSONS.md`、`REVIEW.md`、`plans/TEMPLATE.md`、`test-standards.md`、PR 模板
  >
  > **可选包（已按仓库规模预选推荐项）**：
  > - `[ ] 1. rule-index + subsystems`（路径/后缀规则路由与子系统索引）
  > - `[x] 2. compound-lessons`（错题收口 + `no-prose` 转硬门禁 Skill）
  > - `[ ] 3. repo-hygiene`（周期工具提速 / 单测去脆 / AI Slop 扫荡 Skill）
  > - `[x] 4. task-dispatch`（通用 T0–T4 轻重分流与并行调度 Skill）
  >
  > 回复 **`OK`** 按推荐安装；或回复如 **`只装底座`** / **`全装`** / **`加 3`** / **`只要 4`** 微调。

  收到用户回复后立即进入第 3 步。

### 路由用法（包 1）
在仓库根目录运行所选脚本（下文以 `rule-index` 代称）。`write` 将 `docs/rules/**/*.md` 的 `paths` 和 `docs/architecture/subsystems/*.md` 的 `applies_to` 列表合并到 `docs/rules/INDEX.json`，跳过未声明路由的子系统文档。`check` 仅校验索引一致性。
- `rule-index for --diff [base-ref]` 不传参数时合并暂存、未暂存和未跟踪文件（排除忽略项），传入基准时仅查询 `<base-ref>...HEAD`（如 `rule-index for --diff main`）。两者均排除删除项，无变更时静默成功。

## 第 3 步：填充与无损合并核心模板
- **选装技能**：保留各自的 `<包名>/SKILL.md` 子路径，在 `AGENTS.md` 中仅列已安装技能的路径与触发点（合入复盘、周期体检、接单分流）。
- **`LICENSE`**：统一采用 `templates/LICENSE`（MITNC-1.1，`Copyright (c) 2026 Nian`），若仓库已有包清单（`package.json` / `pyproject.toml` / `Cargo.toml`）或 `README` 协议声明则同步更新。
- **`AGENTS.md`**：填入实测可用的运行环境、构建、静态检查与测试命令；裁剪不需要的文件名后缀；未装包 1 时去掉路由命令。入口只留触发词，细则下沉 `docs/architecture/invariants.md`。按 Unicode 字符计，建议 ≤ 2000，硬上限 3000。确保总行数 **≤ 60 行**。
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
1. 验证 `AGENTS.md` 行数 ≤ 60 行、字符数 ≤ 3000（超过 2000 提醒），且文中引用的所有路径与命令均真实存在。
2. 若安装了包 1，运行一次 `rule-index write` 与 `rule-index check` 确认路由脚本可用。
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
