"""Extract figure bitmaps from PDF and write ``figures_index.json``."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pymupdf

_FIG_CAPTION = re.compile(
    r"(?m)^(Figure|Fig\.?)\s+([0-9][0-9A-Za-z.\-]*)\s*[:.]\s*(.+)$",
    re.I,
)
_FIG_REF = re.compile(r"(?i)\b(?:Figure|Fig\.?)\s+([0-9][0-9A-Za-z.\-]*)")

# 导出位图最大边长（像素）；与 TeX 版心更匹配，减小 PDF 体积
_MAX_FIGURE_EDGE_PX = 1200


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _fig_file_stem(number: str) -> str:
    norm = number.strip().rstrip(".")
    norm = re.sub(r"[^\w.\-]+", "-", norm)
    norm = norm.replace(".", "-")
    return f"fig-{norm}"


def parse_figure_captions(full_text_norm: str) -> list[dict]:
    """Caption lines from normalized text (Figure X.Y: ...)."""

    out: list[dict] = []
    seen: set[str] = set()
    for m in _FIG_CAPTION.finditer(full_text_norm):
        number = m.group(2).rstrip(".")
        if number in seen:
            continue
        seen.add(number)
        out.append(
            {
                "id": f"Fig {number}",
                "number": number,
                "caption_en": _clean(m.group(3))[:500],
            }
        )
    return out


def _page_for_figure(doc: pymupdf.Document, number: str) -> int | None:
    pat = re.compile(rf"(?i)\b(?:Figure|Fig\.?)\s+{re.escape(number)}\b")
    for i in range(len(doc)):
        text = doc[i].get_text("text")
        if pat.search(text):
            return i
    return None


def _scale_pixmap(pix: pymupdf.Pixmap, max_edge: int) -> pymupdf.Pixmap:
    edge = max(pix.width, pix.height)
    if edge <= max_edge:
        return pix
    zoom = max_edge / edge
    mat = pymupdf.Matrix(zoom, zoom)
    return pymupdf.Pixmap(pymupdf.csRGB, pix, mat)


def _largest_image_on_page(
    doc: pymupdf.Document,
    page_index: int,
    *,
    max_edge: int = _MAX_FIGURE_EDGE_PX,
) -> tuple[int, int, bytes] | None:
    page = doc[page_index]
    best: tuple[int, int, bytes] | None = None
    best_area = 0
    for img in page.get_images(full=True):
        xref = img[0]
        try:
            pix = pymupdf.Pixmap(doc, xref)
            if pix.n - pix.alpha >= 4:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            area = pix.width * pix.height
            if area < 4000:  # skip tiny icons
                continue
            if area > best_area:
                best_area = area
                scaled = _scale_pixmap(pix, max_edge)
                best = (scaled.width, scaled.height, scaled.tobytes("png"))
        except Exception:  # noqa: BLE001 — skip broken xrefs
            continue
    return best


def extract_figures(
    pdf_path: Path,
    figures_dir: Path,
    full_text_norm: str,
    *,
    max_figures: int = 24,
) -> dict:
    """Write PNGs under ``figures_dir`` and return index payload."""

    captions = parse_figure_captions(full_text_norm)[:max_figures]
    figures_dir.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []

    doc = pymupdf.open(str(pdf_path))
    try:
        for cap in captions:
            number = cap["number"]
            page = _page_for_figure(doc, number)
            rel_file = f"figures/{_fig_file_stem(number)}.png"
            entry: dict = {
                "id": cap["id"],
                "file": rel_file,
                "page": (page + 1) if page is not None else None,
                "caption_en": cap["caption_en"],
                "caption_zh": None,
                "confidence": "high" if page is not None else "low",
            }
            if page is not None:
                img = _largest_image_on_page(doc, page)
                if img is not None:
                    out_path = figures_dir / Path(rel_file).name
                    out_path.write_bytes(img[2])
                    entry["width"] = img[0]
                    entry["height"] = img[1]
                else:
                    entry["confidence"] = "low"
                    entry["extract_note_zh"] = "该页未识别到足够大的位图对象"
            else:
                entry["extract_note_zh"] = "正文含图号但未在 PDF 页文本中定位；E 节勿虚构插图路径"
            entries.append(entry)

        # Fallback: no caption lines but PDF has large images — export up to 3 unnamed
        if not entries:
            for i in range(min(len(doc), 12)):
                img = _largest_image_on_page(doc, i)
                if img is None:
                    continue
                name = f"fig-page-{i + 1}.png"
                (figures_dir / name).write_bytes(img[2])
                entries.append(
                    {
                        "id": f"Page {i + 1}",
                        "file": f"figures/{name}",
                        "page": i + 1,
                        "caption_en": None,
                        "caption_zh": None,
                        "confidence": "low",
                        "extract_note_zh": "未匹配 Figure 图注；按页导出最大位图",
                    }
                )
                if len(entries) >= 3:
                    break
    finally:
        doc.close()

    return {
        "count": len(entries),
        "figures": entries,
        "note_zh": (
            f"已索引 {len(entries)} 个图文件；Codex 写 E 节时须读 figures/ 内图片并插入相对路径。"
            if entries
            else "未提取到图文件；E 节须说明图未提取原因，勿虚构 ![](figures/...) 路径。"
        ),
    }


def write_figures_index(index: dict, path: Path) -> None:
    path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
