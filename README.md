# article-scholar（MVP‑1）

## 安装

```bash
cd article-scholar
python -m venv .venv
.venv\Scripts\pip install -e .
winget install JohnMacFarlane.Pandoc
# TeX Live（含 xelatex）用于 build-pdf
```

## 固定流程

```powershell
article-scholar run "inputs\your-paper.pdf"
# Codex 写 outputs\your-paper\report.md
article-scholar build-tex "outputs\your-paper"
article-scholar build-pdf "outputs\your-paper"   # 须在 build-tex 成功后
```

| 步骤 | 产出 |
|------|------|
| `run` | **`evidence.json`**、`figures/` |
| Codex | **`report.md`** |
| `build-tex` | `report.tex` |
| `build-pdf` | **`report.pdf`** |

**用户主交付**：`report.md` + `report.pdf`；`evidence.json` 配套保留。

## Codex

`skills/article-scholar-pdf-analysis/SKILL.md`、`AGENTS.md`
