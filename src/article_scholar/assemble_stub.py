from __future__ import annotations

from pathlib import Path

SPEC_GAP = (
    "本节为抽取线索；完整中文 A–H 成稿由 Codex 写入与 PDF 同名的 ``reports/<pdf_stem>.md``（见 ``meta.final_deliverable_md``）。"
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

    if abs_body:
        abstract_section = (
            "【摘要原文证据；非最终中文翻译】\n"
            + abs_body
            + "\n\n【Codex 后处理要求】\n"
            + "- 将上方摘要完整翻译为简体中文，不保留英文句子作为主体。\n"
            + "- 逐句解释研究对象、方法、理论保证、实验结论与可质疑点。\n"
            + "- 涉及 smoother、a posteriori estimator、saturation assumption 等术语时保留英文括注。\n"
            + f"\n（截取备注：{abs_note}）"
        )
        abstract_fill = "heuristic_extract"
    else:
        abstract_section = f"未发现可靠摘要摘录。{abs_note}\n\n{SPEC_GAP}"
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
            "content_zh": "摘要翻译与解析\n\n" + abstract_section,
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
                "核心定理/命题解析（占位）。尚未做公式 OCR 或命题编号对齐。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "D": chapters_bundle,
        "E": {
            "content_zh": (
                "数值/实验解析（占位）。未抽取表格结构与图注对齐。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "F": {
            "content_zh": (
                "理论意义（占位）。需 LLM / 结构化理论抽取后再撰写。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "G": {
            "content_zh": (
                "局限与不足（占位）。暂未区分作者自述与审计性批评。\n"
                + SPEC_GAP
            ),
            "evidence_refs": [],
            "fill_source": "stub",
        },
        "H": h_obj,
    }
