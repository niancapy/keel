# Keel

Keel 为项目提供开发入口、按路径查阅的规则和合入前后的检查流程。

## 初始化与升级

将 Keel 临时克隆到目标项目的 `keel/` 目录。请 Agent 按 [BOOTSTRAP_PROMPT.md](BOOTSTRAP_PROMPT.md) 出示确认卡，或在目标仓库根目录运行以下命令。第二条以确认安装包 2、4 为例。

```bash
python3 keel/scripts/keel-init.py probe --root .
python3 keel/scripts/keel-init.py apply --root . --packs 2,4 --runtime py
```

安装器使用 Python 3.9+ 标准库，只留在 Keel 中。`probe` 只读探查项目配置和已有规则。最近 40 次提交中，同一顶层目录涉及至少 3 次 `fix:` 或 `fix(scope):` 时列为复盘线索，每次提交只计一次。

Monorepo 或至少 500 个文件的项目推荐全选。未识别到项目清单且不超过 5 个文件时只装底座，其余推荐 2、4。`apply` 只补齐 8 个底座文件和所选包中缺失的文件。升级按 [CHANGELOG.md](CHANGELOG.md) 核对差异，保留本地定制。

## 分工

- **脚本做确定性检查**，按配置复制文件、匹配路径、检查工作树与文档，列出证据。
- **模型做语义判断**，核实项目约束、归并错题、评估风险。冲突和高风险操作交人确认。
- **Worker** 按范围实施，回传验证结果与候选错题，对入口、架构不变量和错题池只读。
- **Coordinator** 在并行前冻结契约，安排独立审阅，合入后核对回执、架构与工作树。T2 及以上合入前须通过全量验证，无云端 CI 时本地执行。

[方案模板](templates/docs/plans/TEMPLATE.md) 提供 T2/T3 轻量卡和 T4 裁决单。本地直合可在主工作树的 `.keel/receipts/<branch>.md` 留回执，分支名中的 `/` 换成 `-`。合入并处理完才可删除。

## 可选包

| 编号 | 包 | 何时用 |
| :--- | :--- | :--- |
| 1 | rule-index + subsystems | 按路径或变更查找局部规范与子系统文档 |
| 2 | compound-lessons | 复盘错题，优先转为静态检查或回归测试 |
| 3 | repo-hygiene | 分别处理工具链、测试、冗余代码或性能问题 |
| 4 | task-dispatch | 判定 T0–T4、隔离方式与审阅要求 |
| 5 | keel-check | 只读核对合入后的待办，可提取候选错题 |

安装后按 `AGENTS.md` 中的实际命令运行。路由按规则和子系统文档的路径声明匹配变更。`keel-check` 只读检查工作树、回执与重复修复、架构漂移和文档健康。清理前以主干为 HEAD 核实已合入、工作区干净且末次提交满 24 小时，列出清单待确认。候选错题仅供复核，不计告警。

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
│   │   ├── rule-index.py                   # 规则路由脚本（Python 3）
│   │   └── keel-check.{py,mjs}             # 只读检查（二选一）
│   └── skills/
│       ├── compound-lessons/SKILL.md       # 错题收口与规则下沉
│       ├── repo-hygiene/SKILL.md           # 仓库维护与清理
│       └── task-dispatch/SKILL.md          # 任务分流与并行调度
└── scripts/
    ├── keel-init.py                        # 探查与安装，仅留在 Keel
    └── verify.py                           # 仓库自检脚本
```

## 在 Keel 仓库根目录自检

```bash
python3 scripts/verify.py
```

## 协议

[MITNC-1.1](https://github.com/the-shop/mitnc)，详见 [`LICENSE`](./LICENSE)。
