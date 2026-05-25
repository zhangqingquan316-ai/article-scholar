# article-scholar（MVP‑1）

## 与设计文档的差异（必读）

现行实现 **`mvp‑1‑heuristic‑seg`**：**启发式多分章**（行首编号标题切片）与 **末尾 References/参考文献 区段截取预览**（未做条目结构化）；仍然 **不接 LLM**、不可靠双栏版面还原；《问题定义》级语义解析未达成。

## 安装与运行

```bash
cd article-scholar
python -m venv .venv
.venv\Scripts\pip install -e .
```

### 指定文件夹放 PDF（推荐）

将论文复制到本仓库下的 `inputs/`（见 `inputs/README.md`），然后：

```powershell
article-scholar run "inputs\your-paper.pdf"
```

也可用**任意磁盘路径**：

```powershell
article-scholar run "D:\MyPapers\paper.pdf"
```

产物（默认，**仅一对**，与输入 PDF 主文件名一致）：

- **`reports/<pdf_stem>.json`** — CLI 写入（结构 + `meta.evidence` 抽取证据）  
- **`reports/<pdf_stem>.md`** — **Codex 写入的最终中文成稿**（CLI 只打印 **`FINAL_DELIVERABLE:`** 目标路径，不生成该文件）

不写入 `runs/`、`*_report.zh.*`、`*_deep.zh.*`。若同名已存在，一对文件改为 `<pdf_stem>_<run_id>.json` / `.md`。

**JSON** 含 schema 校验字段与 `meta.evidence` 抽取证据；**`.md` 终稿**由 Codex 撰写，与 JSON 同 stem，对应《问题定义》「人读稿 + 机器结构」成对交付。

输入目录只影响你如何组织源文件，**不会**单独再建一套输出目录。

## 最短自测（无自备 PDF）

```bash
python -m article_scholar.self_test
```

会生成极小 PDF 并跑通流水线；终端应出现 **`SELFTEST_OK`** 与 **`EVIDENCE_JSON:`** 路径（仅写 **`.json`**，不写中间态目录）。

## 在 OpenAI Codex 中与 Agent 联用

- **说明与局限**：`skills/article-scholar-pdf-analysis/SKILL.md`、`skills/article-scholar-pdf-analysis/reference.md`
- **入口**：仓库根 **`AGENTS.md`**（Codex CLI 自动拼进会话指令）；官方：<https://developers.openai.com/codex/guides/agents-md>

**流程**：`pip install -e .` → `article-scholar run …`（得 `.json`）→ Codex 读 JSON → **必须**写入同名 **`.md`** 终稿。Skill：`skills/article-scholar-pdf-analysis/`。
