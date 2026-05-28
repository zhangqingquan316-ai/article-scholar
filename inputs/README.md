# 存放待解析 PDF

```powershell
article-scholar run "inputs\your-paper.pdf"
# Codex → report.md
article-scholar build-tex "outputs\your-paper"
article-scholar build-pdf "outputs\your-paper"
```

交付：`report.md`、`report.pdf`、`evidence.json`（均在 `outputs\your-paper\`）。
