"""Heuristic sectioning (cheap text rules; no OCR / layout)."""

from __future__ import annotations

import re

from article_scholar.chapter_title_zh import format_chapter_title

STUB_NOTE = (
    "【占位】本节为：单文档回退切面（`single_fallback`）。未触发可靠多分章；仅以正文前缀摘录占位。"
)

HEUR_NOTE = (
    "【摘录】本节由启发式按「行首编号标题」切段得到，可能与真实章节错位；"
    "未做多栏版面还原；不得当作权威结构树。"
)


_HEADING_LINE = re.compile(r"^\s*(\d{1,2})([\.)]?)\s+(.+?)\s*$")

# 常见短小英文节名（双栏抽取后常为单词标题）
_SECTION_SHORT_OK = frozenset(
    {
        "methods",
        "methodology",
        "results",
        "discussion",
        "conclusions",
        "conclusion",
        "background",
        "preliminaries",
        "notation",
        "overview",
        "appendix",
        "implementation",
        "experiments",
        "experiment",
    }
)



def chapters_single_fallback(excerpt_zh: str) -> dict:
    return {
        "mode": "single_fallback",
        "chapters": [
            {
                "chapter_id": "doc-whole",
                "title": "全文（未分章）",
                "content_zh": STUB_NOTE + "\n\n【文档前缀摘录 — 仅供参考】\n" + excerpt_zh,
                "evidence_refs": [],
                "fill_source": "stub",
            }
        ],
    }


def _sanitize_title(raw_title: str) -> str | None:
    t = raw_title.strip()
    if len(t) < 4 or len(t) > 220:
        return None
    first = t[0]
    if first.islower() or first in "≤≥=<>+-*/\\∥⟨({[,.;:，。；：":
        return None
    first_word = re.sub(r"[^A-Za-z\u4e00-\u9fff]+", "", t.split()[0]).lower()
    bad_leads = {
        "we",
        "is",
        "are",
        "could",
        "would",
        "where",
        "then",
        "therefore",
        "for",
        "to",
        "of",
        "and",
        "or",
        "with",
        "by",
        "in",
        "on",
    }
    if first_word in bad_leads:
        return None
    if len(t) < 12 and not any(
        tok in _SECTION_SHORT_OK
        for tok in (t.lower(), t.lower().split()[0].rstrip("."))
    ):
        # 放行「短小但常见」节名（如 Methods）；过长标题仍照常过滤
        return None
    if t.startswith("["):
        return None
    low = t.lower()
    blacklist = ("http://", "https://", "doi:", "arxiv:", "@", "##", "```")
    if any(b in low for b in blacklist):
        return None
    digits = sum(c.isdigit() for c in t)
    if digits > max(12, len(t) // 2):
        return None
    if t.endswith(".") and len(t.split()) > 8:
        return None
    return t


def _first_heading_qualifies(number: str, title: str) -> bool:
    tl = title.lower()
    try:
        n = int(number)
    except ValueError:
        return False
    if n == 1:
        return True
    return any(k in tl for k in ("intro", "introduction", "引言", "前言"))


def _collect_heading_candidates(lines: list[str]) -> list[tuple[int, str, str]]:
    """Indices into ``lines``, numeric label, sanitized title."""

    out: list[tuple[int, str, str]] = []
    probe = lines[: min(5000, len(lines))]
    for i, ln in enumerate(probe):
        m = _HEADING_LINE.match(ln)
        if not m:
            continue
        num, _punct, ttl_raw = m.group(1), m.group(2), m.group(3)
        ttl = _sanitize_title(ttl_raw)
        if ttl is None:
            continue

        merged_title = ttl
        if (
            ttl.rstrip().endswith(("-", "–", "—"))
            and
            i + 1 < len(lines)
            and lines[i + 1].strip()
            and not _HEADING_LINE.match(lines[i + 1])
        ):
            nxt = lines[i + 1].strip()
            if len(nxt.split()) <= 12 and len(merged_title) + len(nxt) + 1 <= 200:
                merged_title = merged_title.rstrip("-–— ")
                merged_title = f"{merged_title} — {nxt}"

        if merged_title.endswith(":") and len(merged_title) < 35:
            continue

        out.append((i, num, merged_title))

    merged: list[tuple[int, str, str]] = []
    min_gap_lines = 2
    prev_i = -(10**9)
    for triple in out:
        i = triple[0]
        if i - prev_i < min_gap_lines:
            continue
        merged.append(triple)
        prev_i = i

    starter_idx: int | None = None
    for idx, (_i, num, ttl) in enumerate(merged):
        if _first_heading_qualifies(num, ttl):
            starter_idx = idx
            break
    if starter_idx is None:
        return []

    ordered: list[tuple[int, str, str]] = []
    last_num = 0
    for triple in merged[starter_idx:]:
        try:
            n = int(triple[1])
        except ValueError:
            continue
        if n <= last_num:
            continue
        ordered.append(triple)
        last_num = n

    return ordered[:60]


def _slice_chapter_text(lines: list[str], a: int, b: int | None, *, cap: int) -> str:
    chunk_lines = lines[a : b if b is not None else len(lines)]
    blob = "\n".join(chunk_lines).strip()
    if len(blob) > cap:
        return blob[:cap] + "\n…（章节正文过长已截断）…"
    return blob


def build_chapters_bundle(norm_core_text: str, excerpt_for_single: str) -> tuple[dict, str]:
    """Return ``(report.D block, extra_segmentation_audit_zh_phrase)``."""

    stripped = norm_core_text.strip()
    if len(stripped) < 240:
        return chapters_single_fallback(excerpt_for_single), "正文太短，跳过多分章试探。"

    lines = stripped.split("\n")

    cand = _collect_heading_candidates(lines)
    if len(cand) < 2:
        note = (
            "启发式分章失败：未发现至少两个合格「数字+标题」行首草案。"
            f" （扫描前 {min(380, len(lines))} 行）"
        )
        return chapters_single_fallback(excerpt_for_single), note

    chap_blocks: list[dict] = []
    preamble_until = cand[0][0]
    if preamble_until > 0:
        preamble_body = _slice_chapter_text(lines, 0, preamble_until, cap=9000)
        if len(preamble_body.strip()) > 240:
            chap_blocks.append(
                {
                    "chapter_id": "preamble",
                    "title": "前文区（题名/元数据摘录）",
                    "content_zh": HEUR_NOTE + "\n\n" + preamble_body,
                    "evidence_refs": [],
                    "fill_source": "heuristic_extract",
                }
            )

    for idx, (line_i, num, ttl) in enumerate(cand):
        next_start = cand[idx + 1][0] if idx + 1 < len(cand) else None
        chunk = _slice_chapter_text(lines, line_i, next_start, cap=16_000)
        chap_blocks.append(
            {
                "chapter_id": f"sec-{num}",
                "title": format_chapter_title(num, ttl),
                "heading_en": ttl,
                "content_zh": HEUR_NOTE + "\n\n" + chunk,
                "evidence_refs": [f"§D.heuristic:L{line_i + 1}"],
                "fill_source": "heuristic_extract",
            }
        )

    note = (
        f"启发式结构：检测到 {len(cand)} 个候选编号标题切面，输出 {len(chap_blocks)} 个块（含前文区如有）。"
    )
    return {"mode": "heuristic_outline", "chapters": chap_blocks}, note
