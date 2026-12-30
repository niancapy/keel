# ai-project-bootstrap-kit

一套**工具无关、极简起步、痛点驱动演进**的 AI 研发项目脚手架启动包，适用于任意 Coding Agent（Codex、Cursor、Windsurf、OpenCode、Antigravity、GitHub Copilot、Gemini CLI 等），单 Agent 或多分支并行皆适用。

核心原则：**约束金字塔（0-Token 硬检查与文件名约定优先）+ 冷启动极瘦（`AGENTS.md` ≤ 60 行）+ 按需查文档 + 错题 `no-prose` 下沉门禁**。

## 设计理念：约束金字塔

能用代码结构、文件名和静态工具拦住的事，绝不靠写满 Markdown 去“哄”模型：

1. **底座（首选，0 Token 永久生效）**：严格类型系统、Linter、回归测试、文件名约定（如 `*.hot.*` / `*.contract.*` / `*.gen.*`）。
2. **中层（极简，按需加载）**：`AGENTS.md` 总入口轻宪法 + `invariants.md`（项目目标、量化护栏与机器拦不住的架构不变量）+ `rule-index` 路径路由。
3. **顶层（缓冲，定期销毁）**：`LESSONS.md` 临时错题池（≤ 20 条）+ 周期动作 Skill。错题满 3 次或触发 P0 优先下沉为第 1 层硬检查并**删除原文字**；模型换代或过期条目主动清理，防止老补丁带偏新模型。

## 快速开始

### 方式 1：直接丢给任意 Coding Agent

把本仓库克隆/下载到目标项目旁的临时目录（或直接把本仓库地址发给正在目标项目工作的 Agent），发送：

> 阅读 `ai-project-bootstrap-kit/BOOTSTRAP_PROMPT.md`，按里面的步骤为当前仓库初始化 AI 开发脚手架。

* 默认安装**精简版**（核心文档 + PR 模板，不给小项目加负担）；
* 大型项目或 Monorepo 可追加一句「启用进阶模式」（附加路径路由脚本、子系统索引与周期维护 Skill）；
* 老项目增量迁移会自动跳过业务代码修改，按近 60 天 `git log` 冷启动真实错题，并对历史红灯补增量检查命令。

### 方式 2：给已装旧版脚手架的项目增量升级

> 对照 `ai-project-bootstrap-kit/BOOTSTRAP_PROMPT.md` 将当前仓库已有脚手架无损增量补齐到最新版（保留已有定制规则、不改业务代码、不 commit/push），完成后清理临时目录并汇报差异。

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
│   │   │   └── subsystems/README.md        # 子系统设计索引（进阶版）
│   │   ├── plans/TEMPLATE.md               # 方案与交接单模板（含前置实证核对 + 四选一裁决 + 收尾回执）
│   │   └── rules/test-standards.md         # 反 AI 灌水测试红线（含多工作区并发隔离提示）
│   └── .github/PULL_REQUEST_TEMPLATE.md    # 语义变更与实跑验证 PR 模板
├── optional/
│   ├── scripts/
│   │   ├── rule-index.mjs                  # 零依赖 Node.js 路径/后缀规则路由脚本（write/check/for）
│   │   └── rule-index.py                   # 零依赖 Python 3 路径/后缀规则路由脚本（write/check/for）
│   └── skills/
│       ├── compound-lessons/SKILL.md       # 收口复盘 Skill（错题归档 + no-prose 转硬门禁 + 过时规则清理）
│       └── repo-hygiene/SKILL.md           # 周期大扫除 Skill（工具提速 / 单测去脆 / Slop 扫荡 / 强假设深挖）
└── scripts/verify.py                       # 本仓自检脚本（AGENTS.md 行数 + 双路由脚本 + Skill 格式端到端测试）
```

## 本地自检

```bash
python3 scripts/verify.py
```

## 协议

本项目采用 [MITNC-1.1（MIT + No Capture License）](https://github.com/the-shop/mitnc)，完整条款见根目录 [`LICENSE`](./LICENSE)。
