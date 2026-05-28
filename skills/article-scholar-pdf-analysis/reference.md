# article-scholar · Codex 参阅

## 流程

`run`（**保留 `evidence.json`**）→ 写 **`report.md`** → **`build-tex`** → 确认成功后 **`build-pdf`**。

用户主交付：**`report.md` + `report.pdf`**；`evidence.json` 配套保留。

## 写 `report.md` 前

1. `evidence.json`（`meta.evidence.*`）
2. `figures_index.json` 与 `figures/` 图片
3. 原 PDF（存疑时）

## 各节标准

见 **`SKILL.md`**：A/B/C/D/E/H；C 含解析说明。

## E 节

- 插图语法：`![中文说明](figures/fig-x-y.png){width=65%|70%|75%}`（见 SKILL 宽度表）
- 图后紧接「图中有什么 + 结合文章的分析」列表
- 勿用无宽度、无中文 alt 的 `![Fig N](...)`

## 排版

只改 `report.md` → `build-tex`（模板限制图高 + `[H]` 浮动 + E 节 FloatBarrier）→ `build-pdf`。日志在 `build/`。
