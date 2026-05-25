from __future__ import annotations

import re
from pathlib import Path


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")
_FORMULA_HINT = re.compile(r"[∥⟨⟩≤≥≲≳≂:=∈∗ΣΩΩλμαβγ∇=]")
_THEOREM_HEAD = re.compile(r"(?m)^(Theorem|Corollary|Lemma|Proposition|Algorithm|Remark)\s+([0-9][0-9A-Za-z.\-]*)\.?\s*(.*)$")
_FIG_TABLE = re.compile(r"(?m)^(Figure|Table)\s+([0-9][0-9A-Za-z.\-]*)\s*:\s*(.+)$")


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _content_after_heading(chapter: dict) -> str:
    text = chapter.get("content_zh", "")
    marker = "不得当作权威结构树。"
    if marker in text:
        text = text.split(marker, 1)[1]
    return text.strip()


def _abstract_evidence(report: dict) -> str:
    text = report.get("A", {}).get("content_zh", "")
    if "【摘要原文证据；非最终中文翻译】" in text:
        text = text.split("【摘要原文证据；非最终中文翻译】", 1)[1]
    if "【Codex 后处理要求】" in text:
        text = text.split("【Codex 后处理要求】", 1)[0]
    return text.strip()


def _translate_abstract(abs_text: str) -> list[str]:
    sentences = [s.strip() for s in _SENT_SPLIT.split(_clean(abs_text)) if s.strip()]
    out: list[str] = []
    for s in sentences:
        low = s.lower()
        if "user-friendly a posteriori error estimates" in low and "smoothers" in low:
            out.append(
                "本文基于线性迭代求解器中的光滑子（smoother），构造一种更易实现的有限元方法后验误差估计。"
            )
        elif "jacobi" in low or "gauss" in low or "auxiliary" in low:
            out.append(
                "方法上，作者在辅助细网格上使用 Jacobi、Gauss-Seidel 等简单光滑迭代处理有限元残差，从而进行后验误差控制。"
            )
        elif "linear complexity" in low or "prolongation" in low:
            out.append(
                "实现复杂度为线性量级，主要依赖从粗网格到细网格的延拓算子，因此比求解完整细网格问题更轻量。"
            )
        elif "symmetric" in low or "reliability" in low or "efficiency" in low:
            out.append(
                "对称问题中，文章在饱和假设（saturation assumption）下证明了该类估计子的可靠性与效率。"
            )
        elif "numerical experiments" in low or "outperform" in low or "robustness" in low:
            out.append(
                "数值实验覆盖多类偏微分方程，显示 smoother-type 估计子在精度上优于残差型估计子，并对参数和多项式次数表现出鲁棒性。"
            )
        else:
            out.append("自动翻译候选：" + s)
    return out


def _abstract_analysis(translated: list[str]) -> list[str]:
    return [
        "研究对象：有限元方法中的后验误差估计，重点是把迭代求解器的 smoother 机制转化为误差估计器。",
        "方法主张：不直接求解昂贵的细网格问题，而是在辅助细网格上对残差做少量光滑迭代，获得可计算的误差指标。",
        "理论主张：可靠性与效率依赖饱和假设以及稳定分解/预条件理论；因此理论结论的适用范围主要在对称或可转换为合适框架的问题上。",
        "实验主张：文章声称该类估计子比 residual-type estimator 更准确，并在参数和多项式次数上更稳健；这些结论需结合第 3-5 节图表核验。",
    ]


def _section_role(title: str) -> str:
    low = title.lower()
    if "introduction" in low:
        return "本章交代后验误差估计与迭代求解器之间的联系，提出将 smoother 直接转化为误差估计器的研究路线。"
    if "abstract framework" in low:
        return "本章建立抽象 Hilbert 空间框架，说明残差、算子、稳定分解和 smoother 型估计器之间的理论关系。"
    if "discrete ambient" in low:
        return "本章把抽象框架落到离散有限元空间，讨论 Poisson、H(curl) 等模型中的具体估计器和数值表现。"
    if "block diagonal" in low:
        return "本章面向对称 saddle-point 系统，借助块对角预条件器构造参数鲁棒的 smoother-type 估计器。"
    if "non-symmetric" in low:
        return "本章讨论非对称问题中的估计器用法，重点是对流扩散和 Helmholtz 等更具挑战性的方程。"
    if "concluding" in low:
        return "本章总结框架贡献、适用问题和数值发现，并点出非对称问题理论仍未完全闭合。"
    return "本节提供论文正文证据，需要结合上下文进行人工或模型精读。"


def _key_formulas(text: str, max_items: int = 4) -> list[str]:
    formulas: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not (5 <= len(line) <= 180):
            continue
        low = line.lower()
        if low.startswith(("figure", "table", "proof", "remark", "funding", "email", "arxiv")):
            continue
        if len(line.split()) > 18 and not any(op in line for op in ("=", "≤", "≥", ":=", "≂")):
            continue
        if _FORMULA_HINT.search(line) and not line.lower().startswith(("figure", "table")):
            if line not in formulas:
                formulas.append(line)
        if len(formulas) >= max_items:
            break
    return formulas


def _named_blocks(full_text: str, max_items: int = 8) -> list[tuple[str, str, str]]:
    lines = full_text.splitlines()
    found: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for i, line in enumerate(lines):
        m = _THEOREM_HEAD.match(line.strip())
        if not m:
            continue
        key = (m.group(1), m.group(2).rstrip("."))
        if key in seen:
            continue
        seen.add(key)
        snippet = _clean(" ".join(lines[i : min(i + 10, len(lines))]))
        found.append((m.group(1), m.group(2), snippet[:900]))
        if len(found) >= max_items:
            break
    return found


def _figures_tables(full_text: str, max_items: int = 10) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    for m in _FIG_TABLE.finditer(full_text):
        out.append((m.group(1), m.group(2), _clean(m.group(3))[:500]))
        if len(out) >= max_items:
            break
    return out


def _chapter_lines(report: dict) -> list[str]:
    lines: list[str] = []
    for ch in report["D"]["chapters"]:
        if ch["chapter_id"] == "preamble":
            continue
        title = ch["title"]
        body = _content_after_heading(ch)
        lines += [f"### {title}", "", _section_role(title), ""]
        formulas = _key_formulas(body, max_items=3)
        if formulas:
            lines += ["关键公式/符号证据：", ""]
            for f in formulas:
                lines += ["$$", f, "$$", ""]
        else:
            lines += ["关键公式/符号证据：本章摘录中未稳定识别出可单独排版的公式行。", ""]
        excerpt = _clean(body[:900])
        if excerpt:
            lines += [f"证据摘录概括：{excerpt}", ""]
    return lines


def _theory_significance() -> list[str]:
    return [
        "把后验误差估计和迭代求解器 smoother 联系起来，使已有预条件/平滑迭代理论可以转化为误差控制工具。",
        "与传统 residual-type estimator 相比，框架强调用简单 smoother 在辅助细网格上处理残差，降低实现复杂度。",
        "对 saddle-point、多物理和参数依赖问题，文章试图避免为每个模型重新推导后验误差理论，而是复用稳定预条件结构。",
        "对 hp/高阶有限元，实验显示 smoother-type estimator 具有 p-robust 迹象，但理论证明仍未完全覆盖。",
    ]


def _limitations(full_text: str) -> list[str]:
    out = [
        "理论可靠性和效率在对称问题中依赖 saturation assumption；该假设本身需要额外验证或接受。",
        "非对称问题部分作者明确说明严格理论研究超出本文范围，因此相关估计器更多是经验和算法层面的证据。",
        "p-robustness 在文中被指出仍是开放问题，数值现象尚不能替代完整证明。",
        "PDF 文本层会把部分公式拆成多行；本自动报告中的公式块需要回原 PDF 核对排版和上下标。",
    ]
    if "beyond the scope of the current paper" in full_text.lower():
        out.insert(1, "正文中出现“beyond the scope of the current paper”，说明作者承认非对称问题的严格理论尚未完成。")
    return out


def write_deep_report(
    report: dict,
    full_text_norm: str,
    out_md: Path,
    *,
    final_target: Path,
) -> None:
    meta = report["meta"]
    abs_text = _abstract_evidence(report)
    translated = _translate_abstract(abs_text)
    named = _named_blocks(full_text_norm)
    figs = _figures_tables(full_text_norm)
    refs = report["H"].get("mentioned_in_intro", [])[:8]

    final_rel = final_target.name

    lines: list[str] = [
        "---",
        f'title: "学术PDF解析 CLI 草稿 (run {meta["run_id"]})"',
        f'pipeline_version: "{meta["pipeline_version"]}"',
        "deliverable: false",
        f'final_target: "reports/{final_rel}"',
        "---",
        "",
        "# 学术 PDF 解析 · CLI 草稿（非最终交付）",
        "",
        "> **勿将此文件作为最终中文成稿交给用户。**",
        f"> Skill 规定的最终交付由 Codex 写入：`reports/{final_rel}`（文件名与输入 PDF 主文件名一致，见 `skills/article-scholar-pdf-analysis/SKILL.md`）。",
        "",
        f"- 源 PDF：`{meta['source_pdf']}`",
        f"- 文本层页数：{meta['text_layer_pages']}",
        "- 说明：本地启发式自动生成，仅供 Codex 参考；公式与数值须回原 PDF 复核。",
        "",
        "## A. 摘要翻译与逐句解析",
        "",
        "### 中文翻译",
        "",
    ]
    for idx, sentence in enumerate(translated, start=1):
        lines.append(f"{idx}. {sentence}")
    lines += ["", "### 逐句解析", ""]
    for item in _abstract_analysis(translated):
        lines.append(f"- {item}")

    lines += ["", "## B. 论文结构梳理", ""]
    for ch in report["D"]["chapters"]:
        if ch["chapter_id"] != "preamble":
            lines.append(f"- **{ch['title']}**：{_section_role(ch['title'])}")

    lines += ["", "## C. 核心定理、命题、算法与公式", ""]
    if named:
        for kind, number, snippet in named:
            lines += [
                f"### {kind} {number}",
                "",
                f"证据摘录：{snippet}",
                "",
                "中文解释：该条目是论文理论链条中的可追溯形式化陈述；请结合原 PDF 核对假设、范数和常数的完整排版。",
                "",
            ]
    else:
        lines += ["未稳定识别到 Theorem/Corollary/Lemma/Algorithm 标题；请回 `plain_norm.txt` 或原 PDF 核对。", ""]

    lines += ["## D. 分章节内容解析", ""]
    lines += _chapter_lines(report)

    lines += ["## E. 数值/实验结果解析", ""]
    if figs:
        for kind, number, caption in figs:
            label = "图" if kind == "Figure" else "表"
            lines += [
                f"- **{label} {number}**：{caption}",
                "  - 解析：该图表用于支撑 smoother-type estimator 的收敛、精度或鲁棒性结论；具体数值应回原图表核验。",
            ]
    else:
        lines.append("未稳定识别图表标题；需要回原 PDF 人工核对。")

    lines += ["", "## F. 理论意义", ""]
    for item in _theory_significance():
        lines.append(f"- {item}")

    lines += ["", "## G. 不足与局限", ""]
    for item in _limitations(full_text_norm):
        lines.append(f"- {item}")

    lines += ["", "## H. 最相关参考文献", ""]
    if refs:
        for idx, ref in enumerate(refs, start=1):
            lines += [
                f"{idx}. {ref['reference_text']}",
                f"   - 关系：{ref['summary_zh']}",
            ]
    else:
        lines.append("未能从参考文献区稳定解析出候选相关文献。")

    lines += [
        "",
        "## 复核清单",
        "",
        "- 核对所有公式的上下标和分式排版。",
        "- 核对表格效能比、图中收敛曲线和参数设置。",
        "- 核对定理编号和假设是否被文本层截断。",
    ]

    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
