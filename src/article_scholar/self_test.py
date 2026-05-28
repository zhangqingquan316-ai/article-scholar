from __future__ import annotations

"""生成合成 PDF 并进行一次端到端跑通（不要求用户自备论文）。"""

import json
import os
import sys
import tempfile
from pathlib import Path

import pymupdf

from article_scholar.cli import run_once


def write_synthetic_pdf(path: Path) -> None:
    doc = pymupdf.open()
    try:
        page = doc.new_page()
        body = (
            "TITLE: Synthetic Article for article-scholar self-test\n\n"
            "Abstract: Line one of a tiny abstract. Line two for length.\n\n"
            "Keywords: smoke, test\n\n"
            "1 Introduction\n"
            "Intro paragraph with some content to fill space.\n\n"
            "2 Methods\n"
            "We describe placeholder methodology.\n\n"
            "References\n"
            "[1] Smoke Tester. Synthetic fixtures for parsers. Workshops 3026.\n"
        )
        r = pymupdf.Rect(72, 72, float(page.rect.width) - 72, float(page.rect.height) - 72)
        page.insert_textbox(r, body, fontsize=11)
        path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(path))
    finally:
        doc.close()


def main() -> int:
    fd, raw = tempfile.mkstemp(prefix="article-scholar-selftest-", suffix=".pdf")
    os.close(fd)
    pdf_path = Path(raw)
    try:
        write_synthetic_pdf(pdf_path)
        out = run_once(pdf_path)
        data = json.loads(out.read_text(encoding="utf-8"))
        if data.get("meta", {}).get("pipeline_version") != "mvp-1-heuristic-seg":
            raise RuntimeError("sanity: report missing pipeline tag")
        if "evidence" not in data.get("meta", {}):
            raise RuntimeError("sanity: report missing meta.evidence")
        if not data.get("meta", {}).get("output_package", "").startswith("outputs/"):
            raise RuntimeError("sanity: missing outputs/ package in meta")
        if out.name != "evidence.json":
            raise RuntimeError("sanity: expected evidence.json in output package")
        pkg = out.parent
        if not (pkg / "figures_index.json").is_file():
            raise RuntimeError("sanity: missing figures_index.json")
        print("SELFTEST_OK", out.as_posix())
        return 0
    finally:
        pdf_path.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"SELFTEST_FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
