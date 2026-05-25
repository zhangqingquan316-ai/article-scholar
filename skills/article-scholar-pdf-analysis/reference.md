# article-scholar PDF 解析 · Codex 参阅

实现目录：**`article-scholar/`** 根。

《问题定义》（可选）：`../../../Ariticle_Scholar/学术PDF解析Skill-问题定义与关键要求.md`

---

## 一、对外只有一对文件

| 文件 | 写入方 |
|:---|:---|
| `reports/<pdf_stem>.json` | CLI |
| `reports/<pdf_stem>.md` | **Codex（最终中文成稿）** |

`<pdf_stem>` = 输入 PDF 主文件名（安全化后）。**不再落盘** `runs/`、`*_report.zh.*`、`*_deep.zh.*`。

证据集中在 JSON：

- `meta.evidence.plain_norm` — 归一化全文（极长时截断，见 `plain_norm_truncated`）
- `meta.evidence.segmentation_outline` — 分章线索
- `meta.evidence.references_raw` — 参考文献区原文
- `meta.final_deliverable_md` — 终稿 `.md` 相对路径

---

## 二、CLI 与 Codex 分工

| 角色 | 输出 |
|:---|:---|
| CLI | 仅 **`reports/<pdf_stem>.json`** |
| Codex | **`reports/<pdf_stem>.md`**（必读 JSON 后撰写） |

---

## 三、L2 成稿硬标准

见 **`SKILL.md`**「最终成稿标准」；须中文主体、可追溯、禁止幽灵文献与编造数字。

**章节名称**：B、D 及全文目录中的节名 **必须中文**（如「3 数值实验」）。JSON 里 `meta.evidence.segmentation_outline.chapters[].title` 已为中文展示名；若有 `heading_en` 仅作对照，**不得**写入终稿标题。

---

## 四、阅读顺序（写 `.md` 之前）

1. `reports/<pdf_stem>.json`（全文证据）
2. 原 PDF（定理号、公式排版、表中数字）

---

## 五、风险与纪律

- 扫描件 / 双栏 → 在 G 或文首说明抽取限制  
- 禁止把 JSON 里的英文摘录当终稿正文  
- 禁止只跑 CLI 就声称「已完成解析」  

---

## 六、用户话术

「一键 CLI」只得到 **JSON 证据**；**中文成稿 = Codex 写同名 `.md`**。

---

## 七、UTF-8

文稿与 JSON 均为 UTF-8；Windows 读文件请指定 `encoding=utf-8`。
