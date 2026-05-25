---
name: article-scholar-pdf-analysis
description: >-
  Parse scholarly PDFs with article-scholar CLI, which writes only a same-basename JSON evidence file under reports, then Codex MUST write the final Chinese Markdown report under reports with the same basename. Run pip install -e ., article-scholar run, read the JSON evidence, write the .md A-H report; never fabricate citations, theorem numbers, or table values.
---

# article-scholar PDF 解析（Codex Skill）

> 细则见 **`reference.md`**；仓库根 **`AGENTS.md`** 为最短命令。

## 最终交付（仅两个文件）

对用户只交付 **`reports/`** 下与输入 PDF **主文件名一致** 的一对文件：

| 文件 | 谁写 | 说明 |
|:---|:---|:---|
| **`reports/<pdf_stem>.json`** | CLI（`article-scholar run`） | 机器可读结构 + 抽取证据（含 `meta.evidence` 正文/分章/文献） |
| **`reports/<pdf_stem>.md`** | **Codex** | 最终中文成稿（A–H） |

示例：`inputs/My Paper.pdf` → `reports/My Paper.json` + `reports/My Paper.md`。

- 终端 **`EVIDENCE_JSON:`** / **`FINAL_DELIVERABLE:`** 给出完整路径。
- 若同名 `.json` 或 `.md` 已存在，一对文件改为 **`<pdf_stem>_<run_id>.json`** / **`.md`**。
- **不**再生成 `runs/`、`*_report.zh.*`、`*_deep.zh.*` 等中间态文件。

**仅跑 CLI 而不写 `.md` 终稿 → Skill 任务未完成。**

---

## Agent 硬性操作顺序

1. `cd` **`article-scholar/`** 根。
2. `python -m pip install -e .`（若未安装）。
3. `article-scholar run "path/to/paper.pdf"`。
4. 记下 **`EVIDENCE_JSON:`** 与 **`FINAL_DELIVERABLE:`** 路径。
5. **只读** 该 JSON（重点：`meta.evidence.plain_norm`、`meta.evidence.segmentation_outline`、A–H 字段）；数字/定理/版式存疑 → **原 PDF**。
6. **撰写并保存** `FINAL_DELIVERABLE` 所指 **`.md`**（A–H、中文主体）；禁止编造书目、定理号、表中数字。
7. 向用户交付 **`.md` 终稿路径**；JSON 为配套机器结构，可一并说明。

自检：`python -m article_scholar.self_test` → **`SELFTEST_OK`**；仍须写对应 **`.md`** 终稿。

---

## 最终成稿标准（A–H）

| 模块 | 要求 |
|:---:|------|
| **A** | 摘要完整中译 + 逐主张解析 |
| **B** | 章节层级与逻辑链；**所有章节名称用中文**（如「1 引言」「2 方法」），禁止用英文原标题作目录/小节标题 |
| **C** | 定理/命题/算法或「可检验主张」；公式 `$...$` / `$$...$$` |
| **D** | 每一编号章的中文语义解析；**章标题与 B 一致，一律中文**（可参考 JSON 中 `title`，勿照搬 `heading_en`） |
| **E** | 图表、数字、趋势；无法核验不写死 |
| **F** | 理论意义（回扣正文） |
| **G** | 局限（作者 + 方法 + 工具限制） |
| **H** | 5–8 条可追溯文献 + 与本文关系 |

文首建议 YAML：`title`、`source_pdf`、`run_id`、`generated_by: codex`。

---

## 完成判定

- [ ] CLI 成功，得到成对的 `.json` / 目标 `.md` 路径  
- [ ] 已读 JSON 证据（及必要时 PDF）  
- [ ] 已写入 **`.md` 终稿**，A–H 齐全  
- [ ] 已告知用户终稿路径  

---

## 《问题定义》

可选路径：`../../../Ariticle_Scholar/学术PDF解析Skill-问题定义与关键要求.md`。流水线 **`mvp-1-heuristic-seg`**；L2 终稿由 Codex 按 §1.2 撰写。
