from __future__ import annotations



import argparse

import json

import sys

from pathlib import Path



from article_scholar import __version__

from article_scholar.assemble_stub import build_report_document

from article_scholar.biblio import select_relevant_references, slice_references_tail

from article_scholar.extract_pdf import concatenate_pages, extract_plaintext_pages

from article_scholar.figures_extract import extract_figures, write_figures_index

from article_scholar.ingest import ingest_pdf

from article_scholar.normalize import excerpt_body_head, expand_glued_section_headings, heuristic_abstract, normalize_text

from article_scholar.paths import repo_root

from article_scholar.output_naming import resolve_output_package, sanitized_pdf_slug

from article_scholar.render_md import write_sidecar_json

from article_scholar.intro_citations import build_intro_citation_briefs

from article_scholar.theorem_extract import build_core_theorem_briefs

from article_scholar.segment import build_chapters_bundle

from article_scholar.validate_schema import validate_report

from article_scholar.md2tex import build_report_tex, compile_report_pdf



# Keep full normalized text in JSON for Codex; truncate only at extreme size.

_PLAIN_NORM_JSON_CAP = 2_000_000





def _plain_norm_for_json(norm: str) -> tuple[str, bool]:

    if len(norm) <= _PLAIN_NORM_JSON_CAP:

        return norm, False

    note = f"…（正文已在 JSON 中截断至 {_PLAIN_NORM_JSON_CAP} 字符；请结合原 PDF 核对）…"

    return norm[:_PLAIN_NORM_JSON_CAP] + note, True





def _write_source_link(path: Path, pdf_path: Path) -> None:

    path.write_text(pdf_path.resolve().as_posix() + "\n", encoding="utf-8")





def run_once(pdf_arg: Path) -> Path:

    """Extract PDF → ``outputs/<pdf_stem>/evidence.json`` + ``figures/``; return JSON path."""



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

                + "\n…（H 预览截断；完整文本见 evidence.json ``meta.evidence.references_raw``）…"

            )



    outline_payload = {

        "mode": chapters_bundle.get("mode"),

        "segmentation_audit_zh": seg_audit,

        "bibliography_audit_zh": rf.note_zh,

        "chapters": outline_chapters,

    }



    plain_json, plain_truncated = _plain_norm_for_json(norm)

    intro_citations = build_intro_citation_briefs(body_main, chapters_bundle, rf.references_raw)

    core_theorems = build_core_theorem_briefs(norm)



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



    outputs_root = root / "outputs"

    pdf_slug = sanitized_pdf_slug(pdf_arg)

    pkg = resolve_output_package(outputs_root, pdf_slug=pdf_slug, run_id=run_id)

    pkg.ensure_dirs()



    figures_index = extract_figures(pdf_path, pkg.figures_dir, norm)

    write_figures_index(figures_index, pkg.figures_index_json)

    _write_source_link(pkg.source_link, pdf_path)



    report["meta"]["deliverable_stem"] = pkg.stem

    report["meta"]["output_package"] = str(pkg.package_dir.relative_to(root).as_posix())

    report["meta"]["final_deliverable_md"] = str(pkg.report_md.relative_to(root).as_posix())

    report["meta"]["deliverable_json"] = str(pkg.evidence_json.relative_to(root).as_posix())

    report["meta"]["figures_index"] = str(pkg.figures_index_json.relative_to(root).as_posix())

    report["meta"]["evidence"] = {

        "segmentation_outline": outline_payload,

        "plain_norm": plain_json,

        "plain_norm_truncated": plain_truncated,

        "references_raw": rf.references_raw or "",

        "intro_citations": intro_citations,

        "core_theorems": core_theorems,

        "figures_index": figures_index,

    }



    validate_report(report, schema_path)

    write_sidecar_json(report, pkg.evidence_json)



    print(f"OUTPUT_PACKAGE: {pkg.package_dir.resolve()}")

    print(f"EVIDENCE_JSON: {pkg.evidence_json.resolve()}")

    print(f"FIGURES_INDEX: {pkg.figures_index_json.resolve()}")

    print(f"FINAL_DELIVERABLE: {pkg.report_md.resolve()}")

    return pkg.evidence_json





def cmd_build_tex(package_dir: Path) -> int:

    root = repo_root()

    tex, log = build_report_tex(package_dir, repo_root=root)

    print(f"REPORT_TEX: {tex.resolve()}")

    print(f"BUILD_LOG: {log.resolve()}")

    return 0





def cmd_build_pdf(package_dir: Path) -> int:
    package_dir = package_dir.resolve()
    tex_path = package_dir / "report.tex"
    md_path = package_dir / "report.md"
    if not md_path.is_file():
        raise FileNotFoundError(f"缺少 report.md；请先撰写终稿再 build-tex / build-pdf")
    if not tex_path.is_file():
        raise FileNotFoundError(f"缺少 report.tex；请先执行 build-tex")
    if tex_path.stat().st_size < 500:
        raise RuntimeError("report.tex 过短，可能 build-tex 未成功；请先修复并重新 build-tex")

    pdf, log = compile_report_pdf(package_dir)
    print(f"REPORT_PDF: {pdf.resolve()}")
    print(f"BUILD_LOG: {log.resolve()}")
    return 0


def main(argv: list[str] | None = None) -> int:

    parser = argparse.ArgumentParser(

        prog="article-scholar",

        description="run → evidence.json; report.md; build-tex; build-pdf → report.pdf.",

    )

    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")



    sub = parser.add_subparsers(dest="cmd", required=True)

    p_run = sub.add_parser(

        "run",

        help="步骤 1：PDF → outputs/<pdf_stem>/evidence.json + figures/",

    )

    p_run.add_argument("pdf", type=Path, help="输入 PDF 路径")



    p_tex = sub.add_parser(
        "build-tex",
        help="步骤 4：report.md → report.tex（须先写好 report.md；需 Pandoc）",
    )
    p_tex.add_argument("package_dir", type=Path, help="outputs/<pdf_stem> 目录")

    p_pdf = sub.add_parser(
        "build-pdf",
        help="步骤 5：report.tex → report.pdf（须在 build-tex 成功后执行；需 xelatex）",
    )
    p_pdf.add_argument("package_dir", type=Path, help="outputs/<pdf_stem> 目录")

    args = parser.parse_args(argv)

    try:

        if args.cmd == "run":

            run_once(args.pdf)

        elif args.cmd == "build-tex":

            return cmd_build_tex(args.package_dir)

        elif args.cmd == "build-pdf":

            return cmd_build_pdf(args.package_dir)

    except Exception as e:  # noqa: BLE001 — CLI 薄包装

        print(f"error: {e}", file=sys.stderr)

        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
