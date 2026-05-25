from __future__ import annotations

import json
from pathlib import Path


def render_markdown_zh(report: dict, out_md: Path) -> None:
    """Write human-readable zh report + fenced JSON excerpt for machines."""

    m = report["meta"]
    lines: list[str] = []

    lines += [
        "---",
        f'title: "学术PDF解析证据包 (run {m["run_id"]})"',
        f'pipeline_version: "{m["pipeline_version"]}"',
        "---",
        "",
        "> 由 `article-scholar` 自动生成，定位是证据包，不是最终中文深读报告。",
        "> 最终报告必须由 Codex 基于本文件、JSON、plain_norm.txt 与原 PDF 另行翻译、解析和校验。",
        "",
        f"- 源：`{m['source_pdf']}`",
        f"- 页数（文本抽取尝试）：{m['text_layer_pages']}",
        f"- segmentation：`{m.get('segmentation_notes', '')}`",
        "",
    ]

    heads = ["A", "B", "C", "E", "F", "G"]
    titles = {
        "A": "摘要翻译与解析",
        "B": "论文结构梳理",
        "C": "核心定理/命题解析",
        "E": "数值/实验解析",
        "F": "理论意义",
        "G": "局限与不足",
    }
    for k in heads:
        sec = report[k]
        lines += [f"## {k}. {titles[k]}", "", sec["content_zh"], ""]

    d = report["D"]
    lines += ["## D. 分章节内容解析", "", f"*模式：`{d['mode']}`*", ""]
    for ch in d["chapters"]:
        lines += [f"### {ch['chapter_id']} · {ch['title']}", "", ch["content_zh"], ""]

    h = report["H"]
    lines += [
        "## H. 参考文献与扩展阅读占位",
        "",
        h["notes_zh"],
        "",
    ]
    preview = h.get("references_section_preview")

    lines += ["### 候选相关文献（最多 8 条）"]
    if h["mentioned_in_intro"]:
        for idx, item in enumerate(h["mentioned_in_intro"], start=1):
            lines += [
                f"{idx}. {item['reference_text']}",
                f"   - 说明：{item['summary_zh']}",
            ]
        lines += [""]
    else:
        lines += ["_（暂无）_", ""]

    lines += ["### 关联补充文献（解析）"]
    if h["suggested_related"]:
        lines += [json.dumps(h["suggested_related"], ensure_ascii=False, indent=2), ""]
    else:
        lines += ["_（暂无 — 禁止编造）_", ""]

    # Machine-readable appendix
    lite_h: dict = {
        "mentioned_in_intro": h["mentioned_in_intro"],
        "suggested_related": h["suggested_related"],
    }
    if preview is not None:
        lite_h["references_section_preview_chars"] = len(str(preview))
    lite = {"meta": m, "H": lite_h}
    lines += [
        "## 结构化摘要（可复制）",
        "",
        "```json",
        json.dumps(lite, ensure_ascii=False, indent=2),
        "```",
        "",
    ]

    out_md.write_text("\n".join(lines), encoding="utf-8")


def write_sidecar_json(report: dict, out_json: Path) -> None:
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
