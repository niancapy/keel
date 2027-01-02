# Keel

## 未发布

- 明确 Worker 与 Coordinator 分工、宿主调度边界及合入前后检查。无云端 CI 时在本地全量验证。
- 方案拆为 T2/T3 轻量卡和 T4 裁决单，本地直合用 `.keel/receipts/<branch>.md` 回传，收尾后清理。
- 新增可选的 `keel-check`（Python / Node.js），只读检查工作树、回执与修复记录、架构漂移和文档健康。
- 新增初始化与升级脚本 `scripts/keel-init.py`。`probe` 只读探查，`apply` 安装时不覆盖已有文件。脚本留在 Keel 仓库。
- Python 和 Node.js 版 `keel-check` 仅将干净、满 24 小时且未锁定的 `agent/` 工作树列为清理候选。
- 两版 `keel-check` 加强对 `AGENTS.md` 失效路径、残留 `<FILL` 和 `LESSONS.md` 畸形条目的检查，新增 `--candidates` 提取候选错题。
- 精简 `BOOTSTRAP_PROMPT.md`、`README.md` 和三个 Skill，优先调用脚本，保留需人工判断的要点。

## v2.0

- 底座与四个可选包独立安装，新增一屏确认卡、任务分级、并行回执和盲审阻断边界。
- 双路由脚本支持子系统文档和 `for --diff [base-ref]`，统一路径排序。
- 入口限制 60 行，超过 2000 字符提醒，最多 3000 字符。错题可绑定回归测试退出，容量与滞留提醒不阻断 CI。

## 下游增量升级 Diff 检查清单

- [ ] 从 `AGENTS.md` 的 `keel-template` 标记或安装提交找出旧版底稿，记录已选包。无底稿时逐项人工核对。
- [ ] 用 `git diff --no-index old/templates new/templates` 查看上游变化，再逐文件运行 `git diff --no-index old/templates/AGENTS.md ./AGENTS.md` 等识别本地覆盖。对已选脚本与技能按实际安装路径同样比较。
- [ ] 仅合入适用差异，保留本地命令、红线、架构约束和真实错题。双方都改过的段落逐项确认，避免整文件替换。
- [ ] 已装路由时重新执行 `write`、`check` 和 `for --diff`，核对索引变化。实跑项目验证并检查入口预算后更新标记为 `<!-- keel-template: v2.0 -->`。
