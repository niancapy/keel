# Keel v2.0

- 底座与四个可选包独立安装，新增一屏确认卡、任务分级、并行回执和盲审阻断边界。
- 双路由脚本支持子系统文档和 `for --diff [base-ref]`，统一路径排序。
- 入口限制 60 行，超过 2000 字符提醒，最多 3000 字符。错题可绑定回归测试退出，容量与滞留提醒不阻断 CI。

## 下游增量升级 Diff 检查清单

- [ ] 从 `AGENTS.md` 的 `keel-template` 标记或安装提交找出旧版底稿，记录已选包。无底稿时逐项人工核对。
- [ ] 用 `git diff --no-index old/templates new/templates` 查看上游变化，再逐文件运行 `git diff --no-index old/templates/AGENTS.md ./AGENTS.md` 等识别本地覆盖。对已选脚本与技能按实际安装路径同样比较。
- [ ] 仅合入适用差异，保留本地命令、红线、架构约束和真实错题。双方都改过的段落逐项确认，避免整文件替换。
- [ ] 已装路由时重新执行 `write`、`check` 和 `for --diff`，核对索引变化。实跑项目验证并检查入口预算后更新标记为 `<!-- keel-template: v2.0 -->`。
