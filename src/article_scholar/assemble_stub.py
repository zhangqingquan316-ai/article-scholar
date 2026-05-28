from __future__ import annotations

from pathlib import Path

SPEC_GAP = (
    "本节为抽取线索；完整中文 A–H 成稿由 Codex 写入 ``outputs/<pdf_stem>/report.md``（见 ``meta.final_deliverable_md``）。"
)

PIPELINE_VERSION = "mvp-1-heuristic-seg"


def build_report_document(
    *,
    run_id: str,
    source_pdf_repo_rel: Path,
    source_sha256_hex: str | None,
    page_count: int,
    full_text_norm: str,
    abstract_maybe: tuple[str | None, str],
    chapters_bundle: dict,
    segmentation_audit_zh: str = "",
    bibliography_audit_zh: str = "",
    references_section_preview: str | None = None,
    relevant_references: list[dict[str, str]] | None = None,
) -> dict:
    abs_body, abs_note = abstract_maybe

    codex_a_outline = (
        "【Codex 终稿 A 节结构 — 仅此一节承载以下内容，勿另设 F/G 节】\n"
        "1. ### 摘要中译：完整简体中文翻译。\n"
        "2. ### 主观点解析与理论意义：合并撰写。说明研究对象、方法、理论贡献、"
        "与既有工作关系、实验结论与可质疑点；回扣正文依据。\n"
        "3. ### 局限与不足：紧接上一小节。仅含作者自述局限与方法/证据层面不足；"
        "勿写「本次解析工具限制」或 PDF/OCR 类说明。\n"
        "D 节引言引用：见 JSON ``meta.evidence.intro_citations``（CLI 已解析序号与书目）。\n"
        "术语可保留英文括注（如 smoother、saturation assumption）。\n"
    )

    if abs_body:
        abstract_section = (
            "【摘要原文证据；非最终中文翻译】\n"
            + abs_body
            + "\n\n"
            + codex_a_outline
            + f"\n（截取备注：{abs_note}）"
        )
        abstract_fill = "heuristic_extract"
    else:
        abstract_section = f"未发现可靠摘要摘录。{abs_note}\n\n{codex_a_outline}\n\n{SPEC_GAP}"
        abstract_fill = "stub"

    seg_notes = [
        "启发式多分章（若失败则整篇占位）；未做多栏版面还原。",
        f"切面模式：{chapters_bundle.get('mode', 'single_fallback')}",
    ]
    if segmentation_audit_zh.strip():
        seg_notes.append(segmentation_audit_zh.strip())
    if bibliography_audit_zh.strip():
        seg_notes.append(bibliography_audit_zh.strip())

    if chapters_bundle.get("mode") == "heuristic_outline":
        lines = []
        for ch in chapters_bundle.get("chapters", []):
            lines.append(f"- `{ch['chapter_id']}` {ch['title']}")
        b_body = (
            "论文结构梳理（启发式；不可靠）。以下为按正文行首「编号+标题」猜出的切面列表，"
            "不等价于 TOC 或多栏还原后的层级。\n\n"
            + "\n".join(lines)
            + "\n\n"
            + SPEC_GAP
        )
        b_fill = "heuristic_extract"
    else:
        b_body = (
            "论文结构梳理（占位）。未得到可靠多分章列表；仅以单块占位叙述。\n" + SPEC_GAP
        )
        b_fill = "stub"

    h_notes = [
        "参考文献输出只列候选相关文献，不在报告中粘贴完整 bibliography。",
        SPEC_GAP.strip(),
        bibliography_audit_zh.strip(),
        (
            "完整参考文献原文见 JSON ``meta.evidence.references_raw``。"
            if references_section_preview
            else "未截取到末尾参考文献段落（或版面未留出可匹配标题）。"
        ),
    ]
    h_notes = "\n".join(filter(None, [n.strip() for n in h_notes if isinstance(n, str)]))

    h_obj: dict = {
        "mentioned_in_intro": relevant_references or [],
        "suggested_related": [],
        "notes_zh": h_notes,
    }

    return {
        "meta": {
            "run_id": run_id,
            "pipeline_version": PIPELINE_VERSION,
            "source_pdf": str(source_pdf_repo_rel.as_posix()),
            "source_sha256_hex": source_sha256_hex,
            "text_layer_pages": page_count,
            "segmentation_notes": "\n".join(seg_notes),
            "raw_char_len": len(full_text_norm),
            **(
                {"references_preview_chars": len(references_section_preview)}
                if references_section_preview is not None
                else {}
            ),
        },
        "A": {
            "content_zh": "摘要、主观点与理论意义、局限与不足\n\n" + abstract_section,
            "evidence_refs": [],
            "fill_source": abstract_fill,
        },
        "B": {
            "content_zh": b_body,
            "evidence_refs": [],
            "fill_source": b_fill,
        },
        "C": {
            "content_zh": (
                "核心定理/命题解析（占位）。读 JSON ``meta.evidence.core_theorems``。\n"
                "Codex 终稿 C 节对每个核心定理/命题/推论：中文陈述 + 正文 Proof 的中文证明；"
                "其后 **必填** ``#### 解析说明``（含义、全文作用与理论/应用意义）。\n"
                "无形式化定理时节选核心公式或算法，仍须解析说明；**禁止**「可检验主张」小节。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "D": chapters_bundle,
        "E": {
            "content_zh": (
                "图表与数值实验解析（占位）。读 ``meta.evidence.figures_index`` 与包内 ``figures/``。\n"
                "Codex 终稿 E 节：``![说明](figures/fig-x-y.png)`` + 图中有什么 + 结合文章的分析；"
                "图未提取时勿虚构路径。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "F": {
            "content_zh": (
                "【已并入 A 节】终稿勿设独立「理论意义」章节；请在 A 节「主观点解析与理论意义」中撰写。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "G": {
            "content_zh": (
                "【已并入 A 节】终稿在 A 节「局限与不足」撰写；勿写解析工具/PDF 抽取限制。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "H": h_obj,
    }
