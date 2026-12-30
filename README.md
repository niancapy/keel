# Keel

一套**工具无关、极简起步、痛点驱动演进**的 AI 研发项目脚手架启动包，适用于任意 Coding Agent，单 Agent 或多分支并行皆适用。

核心原则：**约束金字塔（0-Token 硬检查与文件名约定优先）+ 冷启动极瘦（`AGENTS.md` ≤ 60 行）+ 按需查文档 + 错题 `no-prose` 下沉门禁**。

## 设计理念：约束金字塔

能用代码结构、文件名和静态工具拦住的事，绝不靠写满 Markdown 去“哄”模型：

1. **底座（首选，0 Token 永久生效）**：严格类型系统、Linter、回归测试、文件名约定（如 `*.hot.*` / `*.contract.*` / `*.gen.*`）。
2. **中层（极简，按需加载）**：`AGENTS.md` 总入口轻宪法 + `invariants.md`（项目目标、量化护栏与机器拦不住的架构不变量）+ `rule-index` 路径路由。
3. **顶层（缓冲，定期销毁）**：`LESSONS.md` 临时错题池（≤ 20 条）+ 周期动作 Skill。错题满 3 次或触发 P0 优先下沉为第 1 层硬检查并**删除原文字**；模型换代或过期条目主动清理，防止老补丁带偏新模型。

## 快速开始

### 初始化项目

把本仓库克隆/下载到目标项目旁的临时目录（或直接把本仓库地址发给正在目标项目工作的 Agent），发送：

> 阅读 `keel/BOOTSTRAP_PROMPT.md`，按里面的步骤为当前仓库初始化 AI 开发脚手架。

## 安装架构：1 个默认底座 + 4 个独立可选包

| 安装方式 | 包含内容 | 触发方式 |
| :--- | :--- | :--- |
| **精简版（默认底座）** | 核心 6 文档 + LICENSE + PR 模板（小项目零负担） | 口头指定「精简版 / 只装底座」 |
| **自由选装（推荐）** | **底座 + 4 个可选包按需勾选** | 不指定模式时，Agent 静默探测并弹出 **1 屏带默认推荐值的确认卡**，回 `OK` 或按编号微调即可 |
| **进阶模式（快捷全装）** | **底座 + 全部 4 个可选包一次装齐** | 口头指定「启用进阶模式 / 全装」 |

### 4 个独立可选包（`optional/`）
1. **`rule-index` + `subsystems/README.md`**：零依赖路径/后缀规则路由脚本（Node.js / Python 二选一）与子系统索引，适合大型/多模块项目。
2. **`compound-lessons`**：周期/合入收口 Skill，归档候选错题、执行 `no-prose`（文字规则转 Lint/Type/Test 并删原文）及清理过期老规则。
3. **`repo-hygiene`**：周期大扫除 Skill，支持按需单跑工具提速、单测去脆、存量 AI Slop 扫荡与强假设性能/成本深挖。
4. **`task-dispatch`**：工具无关的 **T0–T4 轻重分流与并行调度** Skill（直办 / 单轨快修 / 并行 Worktree / 高危立项 + 先红后绿 + 独立只读审）。

精简模式 = 仅底座，进阶模式 = 底座 + 全 4 包。底座包含 MITNC-1.1 协议模板。明确选包直接安装，否则先看一屏确认卡，回复 `OK` 或指定编号。
`AGENTS.md` 入口只留触发词，细则下沉 `docs/architecture/invariants.md`。按 Unicode 字符计，建议 ≤ 2000，硬上限 3000。

### 路由用法（包 1）
在仓库根目录运行所选脚本（下文以 `rule-index` 代称）。`write` 将 `docs/rules/**/*.md` 的 `paths` 和 `docs/architecture/subsystems/*.md` 的 `applies_to` 列表合并到 `docs/rules/INDEX.json`，跳过未声明路由的子系统文档。`check` 仅校验索引一致性。
- `rule-index for --diff [base-ref]` 不传参数时合并暂存、未暂存和未跟踪文件（排除忽略项），传入基准时仅查询 `<base-ref>...HEAD`（如 `rule-index for --diff main`）。两者均排除删除项，无变更时静默成功。

* 老项目增量迁移会自动跳过业务代码修改，按近 60 天 `git log` 冷启动真实错题，并对历史红灯补增量检查命令。

## 增量升级

参见 [CHANGELOG.md](CHANGELOG.md) 的下游增量升级 Diff 检查清单。

### 升级提示词

> 对照 `keel/BOOTSTRAP_PROMPT.md` 将当前仓库已有脚手架无损增量补齐到最新版（保留已有定制规则、不改业务代码、不 commit/push），完成后清理临时目录并汇报差异。

## 仓库结构

```text
.
├── BOOTSTRAP_PROMPT.md                     # 给任意 Agent 执行的 5 步初始化 SOP
├── templates/
│   ├── LICENSE                             # MITNC-1.1 协议模板（the-shop/mitnc）
│   ├── AGENTS.md                           # 总入口轻宪法（~40 行，环境/约束优先级/红线/文件名约定/路由）
│   ├── LESSONS.md                          # 活跃错题缓冲池（≤20 条，Seen ≥ 3× 或 P0 优先下沉为 Lint 并删文字）
│   ├── REVIEW.md                           # 独立审阅口径（P0/P1/P2 降噪 + 反 AI Slop 与废话注释）
│   ├── docs/
│   │   ├── architecture/
│   │   │   ├── invariants.md               # 项目目标、量化护栏与机器拦不住的架构不变量
│   │   │   └── subsystems/README.md        # 子系统设计索引（可选包 1）
│   │   ├── plans/TEMPLATE.md               # 方案与交接单模板（含前置实证核对 + 四选一裁决 + 收尾回执）
│   │   └── rules/test-standards.md         # 反 AI 灌水测试红线（含多工作区并发隔离提示）
│   └── .github/PULL_REQUEST_TEMPLATE.md    # 语义变更与实跑验证 PR 模板
├── optional/
│   ├── scripts/
│   │   ├── rule-index.mjs                  # 零依赖 Node.js 路径/后缀规则路由脚本（write/check/for）
│   │   └── rule-index.py                   # 零依赖 Python 3 路径/后缀规则路由脚本（write/check/for）
│   └── skills/
│       ├── compound-lessons/SKILL.md       # 收口复盘 Skill（错题归档 + no-prose 转硬门禁 + 过时规则清理）
│       ├── repo-hygiene/SKILL.md           # 周期大扫除 Skill（工具提速 / 单测去脆 / Slop 扫荡 / 强假设深挖）
│       └── task-dispatch/SKILL.md          # T0–T4 分流与并行调度
└── scripts/verify.py                       # 本仓自检脚本（AGENTS.md 行数 + 双路由脚本 + Skill 格式端到端测试）
```

## 本地自检

```bash
python3 scripts/verify.py
```

## 协议

本项目采用 [MITNC-1.1（MIT + No Capture License）](https://github.com/the-shop/mitnc)，完整条款见根目录 [`LICENSE`](./LICENSE)。
