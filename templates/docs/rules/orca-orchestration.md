---
title: Orca 多 Worker 协作契约
paths:
  - "AGENTS.md"
  - "LESSONS.md"
  - "REVIEW.md"
  - "docs/plans/**"
---

# Orca 多 Worker 协作契约

## 角色与边界
- **主控 Bot（Antigravity）**：与主人对齐需求、执行前置实证与四选一裁决（`Adopt / Adapt / Reject / Ask`）、冻结跨模块接口、拆分零重叠文件边界、跟踪 Orca Items、把关合入与汇报，不直接大面积改业务代码。
- **实现 Worker（Codex）**：通过 `orca orchestration worker-start --worktree new-child --agent codex` 在隔离 worktree 施工，严禁越界修改未分配文件，**对根目录 `AGENTS.md` / `invariants.md` / `LESSONS.md` 保持只读**（防并行冲突），改在方案收尾回执或 `worker_done` 汇报中列出候选错题证据。
- **独立 Review Worker**：跨模块或高风险改动合入 `main` 前必须另起干净上下文，按 `REVIEW.md` 检查 P0/P1 与 AI Slop，不复用实现 Worker 上下文自审。

## 合入收口与反熵增
- 每轮修复或阶段合入收口时，由主控统一执行 `.agents/skills/compound-lessons/SKILL.md`：归档候选错题、把 `Seen >= 3x` 或 P0 优先 `no-prose` 下沉为 0-Token 硬检查并删除文字、同步收紧过时验证命令、清理僵尸规则。
- 周期性按需触发 `.agents/skills/repo-hygiene/SKILL.md` 的单一子模式（`tool-speed` / `test-purge` / `slop-audit` / `deep-perf`），低风险项直接修，中高风险项给证据待人工确认。
- 复用同一任务线的 Worker 优先 `orchestration send --to dispatch:<id>`，控制并发总量避免超出服务商并发上限。

## 脚手架反馈闭环
- 实战中发现脚手架本身可优化之处，统一在共享群「脚手架使用」反馈给 Miya：反馈默认先写入 `orca` 分支并同步各项目负责人，能抽象为通用的改进再提炼维护进 `main` 分支。
