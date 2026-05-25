# article-scholar × Codex

请 **`cd` 到本目录**（与 `pyproject.toml` 同级）。

## 必读

- **`skills/article-scholar-pdf-analysis/SKILL.md`**
- **`skills/article-scholar-pdf-analysis/reference.md`**

## 工作流

1. `python -m pip install -e .`
2. `article-scholar run "path/to/paper.pdf"`
3. 读 **`EVIDENCE_JSON:`** 所指 `reports\<pdf_stem>.json`（证据在 `meta.evidence`）
4. **必须**写入 **`FINAL_DELIVERABLE:`** 所指 `reports\<pdf_stem>.md`（最终中文成稿；**B/D 章节名一律中文**）
5. 告知用户 **`.md` 终稿路径**

**不生成** `runs/`、`*_report.zh.*`、`*_deep.zh.*`。仅一对 **`.json` + `.md`**（与 PDF 主文件名一致）。

## 自检

```bash
python -m article_scholar.self_test
```

`SELFTEST_OK` 后仍须写对应 **`.md`** 终稿。

## 父级 Git 根

在父目录 `AGENTS.md` 中引导 `cd article-scholar`。
