# article-scholar

`article-scholar` 是一个配合 Codex 使用的学术 PDF 深读工具。它先用本地 CLI 从论文 PDF 中抽取机器证据、图像和结构化线索，再由 Codex 根据内置 skill 写出中文深读报告，最后可把 Markdown 报告排版成 TeX/PDF。

当前版本重点服务于数学、计算数学、有限元、数值 PDE 等论文的阅读场景，尤其适合需要保留定理、证明、图表、数值实验和参考文献关系的博士生/研究者。

## 这个 Skill 做什么

输入一篇 PDF 后，完整流程会生成一个独立输出包：

```text
outputs/<pdf_stem>/
  evidence.json        # CLI 抽取的机器证据
  figures/             # 从 PDF 提取的图片
  figures_index.json   # 图片索引
  source.link          # 原始 PDF 路径
  report.md            # Codex 写出的中文深读报告，内容权威
  report.tex           # 由 report.md 派生
  report.pdf           # 最终排版 PDF
```

`report.md` 固定包含这些部分：

| 章节 | 内容 |
|---|---|
| A | 摘要中译、主观点解析与理论意义、局限与不足 |
| B | 论文结构梳理 |
| C | 核心定理/命题/算法：陈述、中文证明、解析说明 |
| D | 各章节语义解析 |
| E | 图表和数值实验分析，插入真实提取图片 |
| H | 5-8 条可追溯相关文献 |

## 准备环境

建议在 Windows PowerShell 中使用。需要提前准备：

- Python 3.10+
- Git
- Codex（桌面版或 CLI 均可）
- Pandoc：用于 `report.md -> report.tex`
- TeX Live 或 MiKTeX：需要 `xelatex`，用于 `report.tex -> report.pdf`

安装 Pandoc：

```powershell
winget install --id JohnMacFarlane.Pandoc
```

如果 Pandoc 已安装但当前终端找不到，可以临时加入 PATH：

```powershell
$env:Path = "$env:LOCALAPPDATA\Pandoc;$env:Path"
pandoc --version
```

确认 TeX 环境：

```powershell
xelatex --version
```

## 安装 article-scholar

从 GitHub 克隆项目：

```powershell
git clone https://github.com/zhangqingquan316-ai/article-scholar.git
cd article-scholar
```

创建并安装 Python 环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

也可以使用 Conda：

```powershell
conda create -n article-scholar python=3.11
conda activate article-scholar
python -m pip install -e .
```

检查 CLI 是否可用：

```powershell
article-scholar --help
python -m article_scholar.self_test
```

看到 `SELFTEST_OK` 表示基础抽取流程可运行。

## 安装 Codex Skill

如果你只在本仓库中使用 Codex，仓库根目录的 `AGENTS.md` 会告诉 Codex 基本流程。

如果你希望在任意位置都能让 Codex 调用这个 skill，需要把 skill 安装到本机 Codex skill 目录。

在项目根目录执行：

```powershell
$dest = Join-Path $env:USERPROFILE ".codex\skills\article-scholar-pdf-analysis"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item ".\skills\article-scholar-pdf-analysis\*" $dest -Recurse -Force
```

然后重启 Codex，让它重新加载 skill。

安装后，你可以在 Codex 会话中看到或使用：

```text
article-scholar-pdf-analysis
```

## 如何和 Codex 互动使用

最简单方式是把 PDF 路径发给 Codex，并明确说：

```text
对这篇文章使用 article-scholar-pdf-analysis skill

PDF 路径：
C:\Users\YourName\Desktop\paper.pdf
```

Codex 会按固定顺序执行：

1. `python -m pip install -e .`
2. `article-scholar run "path\to\paper.pdf"`
3. 阅读 `evidence.json`、`figures_index.json` 和 `figures/`
4. 写入 `outputs/<pdf_stem>/report.md`
5. 执行 `article-scholar build-tex "outputs/<pdf_stem>"`
6. 执行 `article-scholar build-pdf "outputs/<pdf_stem>"`
7. 返回 `report.md`、`report.pdf`、`evidence.json` 路径

你也可以把 PDF 放到 `inputs/` 目录：

```powershell
article-scholar run "inputs\your-paper.pdf"
```

但注意：CLI 只负责抽取证据和图片；高质量中文报告必须由 Codex 根据 skill 撰写。

## 手动命令流程

如果你想先手动跑抽取，再让 Codex 继续写报告：

```powershell
article-scholar run "inputs\your-paper.pdf"
```

终端会打印：

```text
OUTPUT_PACKAGE: outputs/<pdf_stem>
EVIDENCE_JSON: outputs/<pdf_stem>/evidence.json
FIGURES_INDEX: outputs/<pdf_stem>/figures_index.json
FINAL_DELIVERABLE: outputs/<pdf_stem>/report.md
```

等 Codex 写完 `report.md` 后，再排版：

```powershell
article-scholar build-tex "outputs\<pdf_stem>"
article-scholar build-pdf "outputs\<pdf_stem>"
```

## 输出和版本管理

默认不建议把论文 PDF、输出报告和图片提交到 GitHub。仓库已经忽略：

```text
outputs/
reports/
runs/
inputs/*.pdf
```

建议提交到 GitHub 的内容是：

- `src/`：CLI 和抽取/转换逻辑
- `skills/article-scholar-pdf-analysis/`：Codex skill
- `templates/`、`filters/`、`scripts/`：TeX/Pandoc 相关支持
- `tests/`：基础测试
- `README.md`、`AGENTS.md`

## 常见问题

### 1. `build-tex` 提示找不到 Pandoc

先确认：

```powershell
where.exe pandoc
pandoc --version
```

如果 Pandoc 安装在用户目录但当前终端没读到 PATH：

```powershell
$env:Path = "$env:LOCALAPPDATA\Pandoc;$env:Path"
```

然后重新执行：

```powershell
article-scholar build-tex "outputs\<pdf_stem>"
```

### 2. `build-pdf` 提示找不到 xelatex

安装 TeX Live 或 MiKTeX，并确保：

```powershell
where.exe xelatex
xelatex --version
```

### 3. 图片和图注偶尔不完全对应

当前图片提取是启发式流程：会根据图注所在页提取较大的位图对象。复杂 PDF 中可能出现同页多图、提取重复或图注错位。Codex 写 E 节时必须核对 `figures_index.json` 和图片本身，并在报告中说明不确定处，不能虚构图像内容。

### 4. `pytest` 是必须的吗

不是。当前测试使用 Python 标准库 `unittest`，可直接运行：

```powershell
python -m unittest discover -s tests
```

如果你习惯用 `pytest`，可以自行安装，但它不是运行 article-scholar 的必要依赖。

## 项目定位

这个项目不是通用 OCR，也不是自动替代论文阅读。它的目标是让 Codex 在读学术 PDF 时有稳定的本地证据包和固定报告结构，从而减少漏读、乱编图表、遗漏证明链等问题。`report.md` 始终是内容权威；`report.tex` 和 `report.pdf` 只是排版派生品。
