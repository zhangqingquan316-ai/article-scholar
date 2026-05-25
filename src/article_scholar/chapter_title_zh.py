"""Heuristic English section headings → Chinese display titles (no LLM)."""

from __future__ import annotations

import re

# Full-title match (lower case key)
_EXACT: dict[str, str] = {
    "introduction": "引言",
    "intro": "引言",
    "background": "背景",
    "related work": "相关工作",
    "related works": "相关工作",
    "literature review": "文献综述",
    "preliminaries": "预备知识",
    "notation": "符号说明",
    "overview": "概述",
    "methods": "方法",
    "methodology": "方法论",
    "materials and methods": "材料与方法",
    "experimental setup": "实验设置",
    "experiments": "实验",
    "experiment": "实验",
    "numerical experiments": "数值实验",
    "numerical results": "数值结果",
    "results": "结果",
    "results and discussion": "结果与讨论",
    "discussion": "讨论",
    "conclusion": "结论",
    "conclusions": "结论",
    "concluding remarks": "结语",
    "summary": "总结",
    "future work": "未来工作",
    "appendix": "附录",
    "appendices": "附录",
    "proofs": "证明",
    "abstract framework": "抽象框架",
    "main results": "主要结果",
    "problem formulation": "问题表述",
    "model": "模型",
    "models": "模型",
    "theory": "理论",
    "analysis": "分析",
    "implementation": "实现",
    "evaluation": "评估",
    "case study": "案例研究",
    "case studies": "案例研究",
    "acknowledgments": "致谢",
    "acknowledgements": "致谢",
    "references": "参考文献",
    "bibliography": "参考文献",
}

# Longer phrases first when scanning substrings
_PHRASE: tuple[tuple[str, str], ...] = tuple(
    sorted(_EXACT.items(), key=lambda kv: -len(kv[0]))
)


def _has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", text))


def translate_section_title(raw: str) -> str:
    """Return a Chinese display label for a section heading (no number prefix)."""

    t = raw.strip()
    if not t:
        return "未命名节"
    if _has_cjk(t):
        return t

    key = re.sub(r"\s+", " ", t.lower()).strip()
    if key in _EXACT:
        return _EXACT[key]

    for phrase, zh in _PHRASE:
        if phrase in key:
            return zh

    # Title Case multi-word: try last significant token
    tokens = [w.strip(".,;:") for w in t.split() if w.strip(".,;:")]
    if tokens:
        last = tokens[-1].lower()
        if last in _EXACT:
            return _EXACT[last]
        if len(tokens) >= 2:
            pair = f"{tokens[-2].lower()} {last}"
            if pair in _EXACT:
                return _EXACT[pair]

    # Unknown English: generic Chinese label (no English in display title)
    return "专节内容"


def format_chapter_title(num: str, raw_heading: str) -> str:
    """``<num> <中文节名>`` for reports and outlines."""

    zh = translate_section_title(raw_heading)
    return f"{num} {zh}"
