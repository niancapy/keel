# AGENTS.md
<!-- keel-template: v2.0 -->

## 1. 环境与验证（必跑）
- 构建：`<FILL: build command>`
- 类型/静态检查：`<FILL: typecheck & lint command>`
- 测试：`<FILL: test command>`（需支持独立运行、不争抢固定端口或全局状态）

## 2. 约束优先级（从高到低）
1. **代码与工具（优先）**：类型系统、Linter、单元测试与文件名约定。能用机器检查的，不写进文档。
2. **核心规范（本文件与 `invariants.md`）**：仅保留机器拦不住的架构不变量、项目目标与量化护栏。
3. **临时错题（`LESSONS.md`）**：缓冲池，按 `LESSONS.md` 规则下沉与清理。

## 3. 默认红线
- **先查证再改动**：涉及陌生 API、外部依赖或大改动前，先查文档或代码实况，不凭记忆猜测。
- **克制改动**：只改当前任务边界内的文件；需改动公共契约或越界文件时，先停下说明原因。
- **克制注释**：不写复述“代码在干嘛（What）”的注释；仅保留解释外部约束或历史原因（Why）的简短注释。
- **高风险确认**：删库、改权限、破坏性迁移、对外发布前必须人工确认。

## 4. 文件名即规则（按需裁剪）
- `*.hot.*`：性能/高频敏感路径，禁止随意引入额外分配、同步阻塞或冗余查库。
- `*.contract.*`：模块间冻结契约，改动前需先确认上下游影响。
- `*.gen.*`：工具生成文件，禁止手动编辑。

## 5. 分工与合入
宿主有多智能体编排器时，调度以宿主为准，仍须遵守以下分工与合入前后检查。确定性检查优先交给脚本，模型只做语义判断。

- **Worker（执行轨）** 对 `AGENTS.md`、`LESSONS.md`、`invariants.md` 只读，回传实跑命令、结果与候选错题。
- **Coordinator（主控/维护者）** 在并行派发前冻结公共契约，负责安排独立审阅与合入后收尾。
- **Pre-Merge Gate**：T2 及以上（完整功能、并行任务或高风险改动）须由独立审阅者按 `REVIEW.md` 只读审查，并通过全量验证。无云端 CI 时由 Coordinator 在本地跑全量。
- **Post-Merge Gate**：每次功能或一批并行分支合入后，Coordinator 运行 `keel-check`，核对 `.keel/receipts/`，按根因归并错题，在 `LESSONS.md` 新增或累加 Seen，架构变化时更新 `invariants.md`。只清理已合入且干净、末次提交已满 24 小时的 `agent/` 工作树和已合入并处理完的回执。

## 6. 按需查阅（不要全量加载）
- 项目目标、量化护栏与架构红线：`docs/architecture/invariants.md`
- 活跃错题避坑：`LESSONS.md`
- 复杂任务立项与交接：`docs/plans/TEMPLATE.md`
- 测试编写红线：`docs/rules/test-standards.md`
- 代码审阅口径：`REVIEW.md`
- 局部目录规范：改动具体模块前，运行 `rule-index for <path>` 或 `rule-index for --diff` 获取对应规则。
