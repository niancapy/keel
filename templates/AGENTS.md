# AGENTS.md

## 1. 环境与验证（必跑；门禁成熟后同步收紧）
- 运行环境：`<FILL: runtime / package manager / local prereqs>`
- 构建：`<FILL: build command>`
- 类型/静态检查：`<FILL: typecheck & lint command>`
- 测试：`<FILL: test command>`（支持独立运行，不争抢固定端口或全局状态）

## 2. 约束优先级（从高到低）
1. **代码与工具（0 Token 优先）**：类型系统、Linter、单元测试与文件名约定。能用机器拦住的，绝不写进文档。
2. **核心规范（本文件与 `invariants.md`）**：仅保留机器拦不住的架构不变量、项目目标与量化护栏。
3. **临时错题（`LESSONS.md`）**：过渡缓冲池，满 3 次或 P0 优先下沉为第 1 层硬检查并删除文字。

## 3. 默认红线
- **实证优先**：涉及陌生 API、外部依赖或大改动前，必须查证最新文档或代码实况，禁止凭记忆猜测。
- **克制改动**：只改当前任务边界内的文件；发现需改动公共契约或越界文件时，先停下说明原因。
- **拒绝废话注释**：严禁编写复述“代码在干嘛（What）”的普通注释；仅保留解释诡异外部约束或历史坑（Why）的极短注释。
- **禁止私改共享规范**：实现 Worker/分支默认对 `AGENTS.md`、`invariants.md`、`LESSONS.md` 只读；候选错题记在方案或汇报中，合入后由主控统一收口。
- **高风险确认**：删库、改权限、破坏性迁移、未授权 push/发布前必须人工确认。

## 4. Orca 协作分工（详情见 `docs/rules/orca-orchestration.md`）
- **主控（Antigravity）**：需求对齐、前置实证与四选一裁决、拆分零重叠边界任务、合入收口执行 `compound-lessons` 与周期 `repo-hygiene`。
- **施工（Codex Worker）**：在隔离 `worktree` 编码并实跑验证，交付语义变更、验证输出与候选错题。
- **盲审（独立 Review Worker）**：跨模块/高风险改动合入前，另起干净上下文按 `REVIEW.md` 做 P0/P1/Slop 审阅。

## 5. 文件名即规则（按需裁剪）
- `*.hot.*`：性能/高频敏感路径，禁止随意引入额外分配、同步阻塞或冗余查库。
- `*.contract.*`：模块间冻结契约，改动前需先确认上下游影响。
- `*.gen.*`：工具生成文件，禁止手动编辑。

## 6. 按需查阅（不要全量加载）
- 项目目标、量化护栏与架构红线：`docs/architecture/invariants.md`
- Orca 多 Worker 协作契约：`docs/rules/orca-orchestration.md`
- 活跃错题避坑：`LESSONS.md`
- 复杂任务立项与交接：`docs/plans/TEMPLATE.md`
- 测试编写红线：`docs/rules/test-standards.md`
- 代码审阅口径：`REVIEW.md`
- 局部目录规范：改动具体模块前，运行 `rule-index for <path>` 获取对应规则。
