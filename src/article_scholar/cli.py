from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from article_scholar import __version__
from article_scholar.assemble_stub import build_report_document
from article_scholar.biblio import select_relevant_references, slice_references_tail
from article_scholar.extract_pdf import concatenate_pages, extract_plaintext_pages
from article_scholar.ingest import ingest_pdf
from article_scholar.normalize import excerpt_body_head, expand_glued_section_headings, heuristic_abstract, normalize_text
from article_scholar.paths import repo_root
from article_scholar.output_naming import deliverable_paths, sanitized_pdf_slug
from article_scholar.render_md import write_sidecar_json
from article_scholar.chapter_title_zh import format_chapter_title
from article_scholar.segment import build_chapters_bundle
from article_scholar.validate_schema import validate_report

# Keep full normalized text in JSON for Codex; truncate only at extreme size.
_PLAIN_NORM_JSON_CAP = 2_000_000


def _plain_norm_for_json(norm: str) -> tuple[str, bool]:
    if len(norm) <= _PLAIN_NORM_JSON_CAP:
        return norm, False
    note = f"…（正文已在 JSON 中截断至 {_PLAIN_NORM_JSON_CAP} 字符；请结合原 PDF 核对）…"
    return norm[:_PLAIN_NORM_JSON_CAP] + note, True


def run_once(pdf_arg: Path) -> Path:
    """Extract PDF → write ``reports/<pdf_stem>.json`` only; return JSON path."""

    root = repo_root()
    run_id, pdf_path, sha = ingest_pdf(root, pdf_arg)

    schema_path = root / "schemas" / "report.v1.json"

    n_pages, per_page = extract_plaintext_pages(pdf_path)
    concat = concatenate_pages(per_page)
    norm = normalize_text(expand_glued_section_headings(concat))

    abs_maybe = heuristic_abstract(norm)
    rf = slice_references_tail(norm)
    body_main = rf.main_text_before
    relevant_references = select_relevant_references(rf.references_raw, body_main)

    excerpt_for_single = excerpt_body_head(body_main, skip_substring=abs_maybe[0])
    chapters_bundle, seg_audit = build_chapters_bundle(body_main, excerpt_for_single)

    outline_chapters: list[dict] = []
    for ch in chapters_bundle.get("chapters", []):
        entry: dict = {"id": ch["chapter_id"], "title": ch["title"]}
        heading_en = ch.pop("heading_en", None)
        if heading_en:
            entry["heading_en"] = heading_en
        outline_chapters.append(entry)

    refs_preview: str | None = None
    if rf.references_raw:
        refs_preview = rf.references_raw.strip()
        if len(refs_preview) > 12_000:
            refs_preview = (
                refs_preview[:12_000]
                + "\n…（H 预览截断；完整文本见 JSON ``meta.evidence.references_raw``）…"
            )

    outline_payload = {
        "mode": chapters_bundle.get("mode"),
        "segmentation_audit_zh": seg_audit,
        "bibliography_audit_zh": rf.note_zh,
        "chapters": outline_chapters,
    }

    plain_json, plain_truncated = _plain_norm_for_json(norm)

    try:
        source_pdf_meta = str(pdf_path.relative_to(root).as_posix())
    except ValueError:
        source_pdf_meta = pdf_path.as_posix()

    report = build_report_document(
        run_id=run_id,
        source_pdf_repo_rel=Path(source_pdf_meta),
        source_sha256_hex=sha,
        page_count=n_pages,
        full_text_norm=norm,
        abstract_maybe=abs_maybe,
        chapters_bundle=chapters_bundle,
        segmentation_audit_zh=seg_audit,
        bibliography_audit_zh=rf.note_zh,
        references_section_preview=refs_preview,
        relevant_references=relevant_references,
    )

    reports = root / "reports"
    pdf_slug = sanitized_pdf_slug(pdf_arg)
    out_json, out_md, stem = deliverable_paths(reports, pdf_slug=pdf_slug, run_id=run_id)

    report["meta"]["deliverable_stem"] = stem
    report["meta"]["final_deliverable_md"] = str(out_md.relative_to(root).as_posix())
    report["meta"]["deliverable_json"] = str(out_json.relative_to(root).as_posix())
    report["meta"]["evidence"] = {
        "segmentation_outline": outline_payload,
        "plain_norm": plain_json,
        "plain_norm_truncated": plain_truncated,
        "references_raw": rf.references_raw or "",
    }

    validate_report(report, schema_path)
    write_sidecar_json(report, out_json)

    print(f"EVIDENCE_JSON: {out_json.resolve()}")
    print(f"FINAL_DELIVERABLE: {out_md.resolve()}")
    return out_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="article-scholar", description="PDF → evidence JSON + final .md target.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run", help="single PDF → reports/<pdf_stem>.json (Codex writes <pdf_stem>.md)")
    p_run.add_argument("pdf", type=Path, help="输入 PDF 路径")

    args = parser.parse_args(argv)
    if args.cmd == "run":
        try:
            run_once(args.pdf)
        except Exception as e:  # noqa: BLE001 — CLI 薄包装
            print(f"error: {e}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
