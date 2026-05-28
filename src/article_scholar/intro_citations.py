"""Parse numeric citations in the introduction and align them with bibliography entries."""

from __future__ import annotations

import re

from article_scholar.biblio import (
    ReferenceEntry,
    _NUMERIC_CITE,
    expand_citation_labels,
    parse_numeric_references,
)

_INTRO_TITLE = re.compile(r"(introduction|引言|前言)", re.I)
_HEADING_TWO = re.compile(r"(?m)^\s*2[\.)]\s+\S")

_HEUR_NOTE = "不得当作权威结构树。"


def _strip_heuristic_wrapper(text: str) -> str:
    if _HEUR_NOTE in text:
        text = text.split(_HEUR_NOTE, 1)[1]
    return text.strip()


def extract_introduction_text(body_main: str, chapters_bundle: dict) -> tuple[str, str]:
    """Return ``(intro_text, source_note_zh)``."""

    for ch in chapters_bundle.get("chapters", []):
        title_blob = f"{ch.get('title', '')} {ch.get('heading_en', '')}"
        if _INTRO_TITLE.search(title_blob):
            raw = _strip_heuristic_wrapper(ch.get("content_zh", ""))
            if len(raw) >= 80:
                return raw, f"来自分章切片：{ch.get('title', '')}"

    # Fallback: from body start until line starting with "2." / "2 "
    m = _HEADING_TWO.search(body_main)
    if m:
        chunk = body_main[: m.start()].strip()
        if len(chunk) >= 80:
            return chunk, "来自正文前缀至「2」号章节标题前"

    head = body_main[:12_000].strip()
    return head, "未识别引言章；使用前部正文作为引言区近似"


def _sentence_window(text: str, start: int, end: int, *, pad: int = 220) -> str:
    left = max(0, start - pad)
    right = min(len(text), end + pad)
    window = text[left:right].strip()
    window = re.sub(r"\s+", " ", window)
    return window


def _authors_hint(reference_text: str) -> str:
    """Best-effort author line from a bibliography entry (no LLM)."""

    body = reference_text
    if body.startswith("["):
        body = re.sub(r"^\[\d{1,3}\]\s*", "", body)
    # Often "Surname, Initials, ..." or "Surname and Other"
    chunk = body[:160]
    year = re.search(r"\b(19|20)\d{2}\b", chunk)
    if year:
        chunk = chunk[: year.start()].strip(" ,.;")
    chunk = chunk.split(".")[0].strip()
    if len(chunk) > 120:
        chunk = chunk[:120] + "…"
    return chunk or "（未能从书目条目中解析作者）"


def build_intro_citation_briefs(
    body_main: str,
    chapters_bundle: dict,
    references_raw: str | None,
) -> dict:
    """Structured introduction citation groups for ``meta.evidence`` (not for pasting into MD)."""

    intro_text, intro_source = extract_introduction_text(body_main, chapters_bundle)
    by_label: dict[str, ReferenceEntry] = {
        e.label: e for e in parse_numeric_references(references_raw)
    }

    groups: list[dict] = []
    seen_at: set[tuple[int, str]] = set()

    for match in _NUMERIC_CITE.finditer(intro_text):
        labels = expand_citation_labels(match.group(1))
        if not labels:
            continue
        key = (match.start(), ",".join(labels))
        if key in seen_at:
            continue
        seen_at.add(key)

        resolved: list[dict[str, str]] = []
        missing: list[str] = []
        for label in labels:
            entry = by_label.get(label)
            if entry:
                resolved.append(
                    {
                        "label": label,
                        "reference_text": entry.text,
                        "authors_hint": _authors_hint(entry.text),
                    }
                )
            else:
                missing.append(label)

        groups.append(
            {
                "kind": "single" if len(labels) == 1 else "multiple",
                "labels": labels,
                "context_excerpt": _sentence_window(intro_text, match.start(), match.end()),
                "entries": resolved,
                "missing_labels": missing,
            }
        )

    return {
        "intro_source_zh": intro_source,
        "intro_char_len": len(intro_text),
        "citation_groups": groups,
        "has_numeric_cites_in_intro": bool(groups),
    }
