# 子系统设计索引

> 仅在大型项目或 Monorepo 中按需维护。每个子系统文档保持精简（建议 ≤ 80 行），只记录边界、数据流与不变量，不复述代码细节。

| 子系统 | 路径 | 职责边界 | 设计文档 |
| :--- | :--- | :--- | :--- |
| `<FILL: core>` | `src/core/` | `<FILL: 核心领域逻辑>` | `./core.md` |

为 `core.md` 添加以下文件头后运行 `rule-index write`。`rule-index` 会跳过缺少文件头或 `applies_to` 的文档，仍可手工查阅。

```yaml
---
title: 核心领域
applies_to: ["src/core/**"]
---
```
