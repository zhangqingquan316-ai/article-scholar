# 存放待解析 PDF

将 **`*.pdf`** 放在本目录后，在仓库根执行：

```powershell
article-scholar run "inputs\your-paper.pdf"
```

**输出（仅一对，与 PDF 主文件名一致）：**

- `reports/your-paper.json` — CLI 证据（Codex 阅读）  
- `reports/your-paper.md` — 最终中文成稿（**Codex 撰写**；路径见终端 **`FINAL_DELIVERABLE:`**）

> `inputs/**/*.pdf` 已在 `.gitignore` 中。
