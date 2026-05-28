---
name: article-scholar-pdf-analysis
description: >-
  PDF → outputs/<pdf_stem>/evidence.json; Codex writes report.md; build-tex then build-pdf.
  Deliver report.md + report.pdf (+ evidence.json). Never fabricate citations, numbers, or figure paths.
---

# article-scholar PDF 解析（Codex Skill）

> 成稿细则见 **`reference.md`**；仓库根 **`AGENTS.md`** 为最短命令。

## 固定流程（五步，按序执行）

| 步 | 命令 / 动作 | 产出 |
|:--:|-------------|------|
| 1 | `python -m pip install -e .`（未装时） | 环境 |
| 2 | `article-scholar run "path/to/paper.pdf"` | **`evidence.json`**、`figures/`、`figures_index.json` |
| 3 | 读 evidence + `figures/`，**写入** `report.md` | **`report.md`（内容权威）** |
| 4 | `article-scholar build-tex "outputs/<pdf_stem>"` | `report.tex`（中间产物） |
| 5 | 确认步骤 4 成功后，`article-scholar build-pdf "outputs/<pdf_stem>"` | **`report.pdf`** |

- 第 3 步未完成 → 不得执行第 4、5 步。
- 第 5 步 **必须在第 4 步成功之后**；`build-pdf` 会检查 `report.tex` 已存在且非占位内容。
- 内容修改只改 `report.md`，改后重新执行第 4、5 步。

**依赖**：Pandoc（`winget install JohnMacFarlane.Pandoc`）；TeX Live 的 `xelatex`（`build-pdf`）。装后新开终端。

## 向用户交付

| 文件 | 说明 |
|:---|:---|
| **`report.md`** | 中文深读成稿（主交付） |
| **`report.pdf`** | 排版 PDF（主交付） |
| **`evidence.json`** | CLI 机器证据（配套保留） |

同目录还有 `figures/`、`report.tex`、`source.link` 等。

---

## 输出包

```text
outputs/<pdf_stem>/
  evidence.json       # 步骤 2（保留输出）
  figures/            # 步骤 2
  report.md           # 步骤 3
  report.tex          # 步骤 4
  report.pdf          # 步骤 5
```

---

## `report.md` 结构（A/B/C/D/E/H）

| 模块 | 要求 |
|:---:|------|
| **A** | `### 摘要中译` → `### 主观点解析与理论意义` → `### 局限与不足`（无独立 F/G） |
| **B** | 中文章节层级与逻辑链 |
| **C** | 陈述 + 中文证明 + **`#### 解析说明`** |
| **D** | 各章中文解析；引言读 `intro_citations` |
| **E** | 见下「E 节插图与排版」 |
| **H** | 5–8 条可追溯文献 |

禁止编造定理号、表中数字、文献或 `figures/` 路径。

### E 节插图与排版（图 + 解说一体）

- **禁止**裸 `![Fig 1](figures/fig-1.png)`；须中文 alt，并带 Pandoc 宽度：
  ```markdown
  ### 图 3.1（原 Fig. 3.1：……）

  ![图 3.1 中文说明](figures/fig-3-1.png){width=70%}

  - **图中/表中有什么**：……
  - **结合文章的分析（必填）**：……
  ```
- 图与列表之间 **不要** 再插空行或新标题；解说紧接图片。
- 默认宽度（未特别说明时）：

| 图类型 | `{width=...}` |
|:---|:---|
| 收敛曲线、误差–自由度图 | `65%` |
| 网格/剖分图 | `75%` |
| 其它实验图 | `70%` |

- `build-tex` 会将图限制在版心内并尽量与解说同页；改图宽只改 `report.md` 后重跑 `build-tex` / `build-pdf`。

---

## 完成判定

- [ ] 步骤 2：`evidence.json` 已生成并保留
- [ ] 步骤 3：`report.md` 已写入，A/B/C/D/E/H 达标
- [ ] 步骤 4：`build-tex` 成功
- [ ] 步骤 5：`build-pdf` 成功，`report.pdf` 已生成
- [ ] 已告知用户 **`report.md`、`report.pdf`、`evidence.json`** 路径
