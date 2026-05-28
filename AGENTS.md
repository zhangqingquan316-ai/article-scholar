# article-scholar × Codex

请 **`cd` 到本目录**（与 `pyproject.toml` 同级）。

## 必读

- **`skills/article-scholar-pdf-analysis/SKILL.md`**
- **`skills/article-scholar-pdf-analysis/reference.md`**

## 工作流（固定顺序）

1. `python -m pip install -e .`
2. `article-scholar run "path/to/paper.pdf"` → **`evidence.json`** + `figures/`
3. 读 evidence，**写入** `outputs/<pdf_stem>/report.md`
4. `article-scholar build-tex "outputs/<pdf_stem>"`
5. 确认 `build-tex` 成功后，`article-scholar build-pdf "outputs/<pdf_stem>"`
6. 告知用户 **`report.md`、`report.pdf`、`evidence.json`** 路径

Pandoc + TeX Live（`xelatex`）；装后新开终端。
