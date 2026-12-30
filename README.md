# Keel

面向 Coding Agent 的项目脚手架模板，工具无关。核心做法是优先用类型系统、Linter、测试和文件名约定（如 `*.hot.*`、`*.contract.*`、`*.gen.*`）约束代码，只在仓库里保留极少量的常驻文档（`AGENTS.md` ≤ 60 行 / 3000 字符），其余规范按路径按需读取，重复出现的错题沉淀为自动化检查后删除文字记录。

## 使用方法

### 初始化

将本仓库克隆到目标项目旁的临时目录 `keel/`（或把仓库地址发给正在目标项目工作的 Agent，让其先克隆到临时目录 `keel/`），再发送：

> 阅读 `keel/BOOTSTRAP_PROMPT.md`，按里面的步骤为当前仓库初始化 AI 开发脚手架。

未指定模式时，Agent 会根据当前仓库情况列出推荐项供确认；也可以直接指定「只装底座」或「全装」。对已有项目增量接入时，不会修改业务代码。

### 升级

需要更新已有脚手架时（改动清单见 [CHANGELOG.md](CHANGELOG.md)），发送：

> 对照 `keel/BOOTSTRAP_PROMPT.md` 将当前仓库已有脚手架无损增量补齐到最新版（保留已有定制规则、不改业务代码、不 commit/push），完成后清理临时目录并汇报差异。

## 组成

默认安装包含 `templates/` 下的基础文档、协议与 PR 模板，另外提供 4 个独立可选包（`optional/`）：

- **`rule-index` + `subsystems/README.md`**：零依赖规则路由脚本（Node.js / Python 二选一）与子系统索引。`rule-index write` 扫描 `docs/rules/` 和 `docs/architecture/subsystems/` 中的 `paths` / `applies_to`，`rule-index for --diff [base-ref]` 按变更文件查对应规则。
- **`compound-lessons`**：收口复盘 Skill，将高频或高危错题转为 Lint/类型/测试检查，并清理过期条目。
- **`repo-hygiene`**：周期维护 Skill，用于工具链提速、整理测试、清理冗余代码和性能排查。
- **`task-dispatch`**：按任务复杂度（T0–T4）决定直办、单分支修改、并行 worktree 还是先出方案。

## 仓库结构

```text
.
├── BOOTSTRAP_PROMPT.md                     # 初始化与升级 SOP
├── templates/
│   ├── LICENSE                             # MITNC-1.1 协议模板
│   ├── AGENTS.md                           # 入口约束文档（≤ 60 行）
│   ├── LESSONS.md                          # 临时错题池（≤ 20 条）
│   ├── REVIEW.md                           # 代码审阅分级与口径
│   ├── docs/
│   │   ├── architecture/
│   │   │   ├── invariants.md               # 项目目标与架构不变量
│   │   │   └── subsystems/README.md        # 子系统索引（可选）
│   │   ├── plans/TEMPLATE.md               # 方案与交接模板
│   │   └── rules/test-standards.md         # 测试规范
│   └── .github/PULL_REQUEST_TEMPLATE.md    # PR 模板
├── optional/
│   ├── scripts/
│   │   ├── rule-index.mjs                  # 规则路由脚本（Node.js）
│   │   └── rule-index.py                   # 规则路由脚本（Python 3）
│   └── skills/
│       ├── compound-lessons/SKILL.md       # 错题收口与规则下沉
│       ├── repo-hygiene/SKILL.md           # 仓库维护与清理
│       └── task-dispatch/SKILL.md          # 任务分流与并行调度
└── scripts/verify.py                       # 仓库自检脚本
```

## 自检

```bash
python3 scripts/verify.py
```

## 协议

[MITNC-1.1](https://github.com/the-shop/mitnc)，详见 [`LICENSE`](./LICENSE)。
