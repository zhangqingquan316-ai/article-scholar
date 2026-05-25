"""Heuristic bibliography / references block slicing and light ranking."""

from __future__ import annotations

import re
from dataclasses import dataclass


_REF_HEAD_LINE = re.compile(
    r"""(?im)^\s*(
          references
        | bibliography
        | literature\s+cited
        | works\s+cited
        | citations
        | 参考文献
        | 参考文献列表
      )\s*[:\.]?\s*$""",
    re.VERBOSE,
)


@dataclass(frozen=True, slots=True)
class ReferenceTail:
    main_text_before: str
    references_raw: str | None
    note_zh: str


@dataclass(frozen=True, slots=True)
class ReferenceEntry:
    label: str
    text: str


def slice_references_tail(norm_text: str, *, anchor_min_ratio: float = 0.22) -> ReferenceTail:
    """Split ``norm_text`` near a trailing References-style heading.

    * ``main_text_before`` excludes the bibliography block heading + body when found.
    * ``references_raw`` keeps heading line + bibliography body (truncate guard below).
    * Heuristic-only: may split wrong on front-matter mentioning “references”.
    """

    if not norm_text.strip():
        return ReferenceTail("", None, "空文本：无参考文献分段。")

    min_pos = int(len(norm_text) * anchor_min_ratio)
    matches = list(_REF_HEAD_LINE.finditer(norm_text))
    back = [m for m in matches if m.start() >= min_pos]
    if not back:
        return ReferenceTail(norm_text.strip(), None, "未在后段匹配到 References/参考文献类标题（启发式）；全文用于章节分段。")

    m = max(back, key=lambda x: x.start())
    idx = m.start()
    refs = norm_text[idx:].lstrip("\n")
    refs = refs[:80_000]  # giant safety cap — still previews start in report
    main = norm_text[:idx].rstrip()

    min_main_chars = max(160, len(norm_text.strip()) // 5)
    if len(main.strip()) < min_main_chars:
        return ReferenceTail(norm_text.strip(), None, "匹配到参考文献标题但前置正文过短；放弃截取以防误删。")

    return ReferenceTail(main, refs, "参考文献区：末尾启发式截取；条目未结构化解析。")


_NUMERIC_REF_START = re.compile(r"(?m)^\s*\[(\d{1,3})\]\s+")
_NUMERIC_CITE = re.compile(r"\[((?:\d{1,3}\s*(?:[-,]\s*)?)+)\]")


def parse_numeric_references(references_raw: str | None) -> list[ReferenceEntry]:
    """Parse numeric references like ``[12] ...`` with multiline continuations."""

    if not references_raw:
        return []

    matches = list(_NUMERIC_REF_START.finditer(references_raw))
    entries: list[ReferenceEntry] = []
    for idx, match in enumerate(matches):
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(references_raw)
        raw = references_raw[start:end].strip()
        raw = re.sub(r"\s+", " ", raw)
        if raw:
            entries.append(ReferenceEntry(label=match.group(1), text=raw))
    return entries


def _expand_citation_payload(payload: str) -> list[str]:
    out: list[str] = []
    for part in re.split(r"\s*,\s*", payload):
        if not part:
            continue
        if "-" in part:
            left, right = [p.strip() for p in part.split("-", 1)]
            if left.isdigit() and right.isdigit():
                a, b = int(left), int(right)
                if 0 < a <= b and b - a <= 10:
                    out.extend(str(n) for n in range(a, b + 1))
                continue
        if part.strip().isdigit():
            out.append(str(int(part.strip())))
    return out


def select_relevant_references(
    references_raw: str | None,
    evidence_text: str,
    *,
    max_items: int = 8,
    scan_chars: int = 18_000,
) -> list[dict[str, str]]:
    """Return a small auditable bibliography subset.

    The selector is intentionally conservative: it ranks references that are
    cited early in the paper body, then falls back to the bibliography head.
    It does not invent related work summaries.
    """

    entries = parse_numeric_references(references_raw)
    if not entries:
        return []

    by_label = {entry.label: entry for entry in entries}
    head = evidence_text[:scan_chars]
    ranked: list[str] = []
    seen: set[str] = set()
    for match in _NUMERIC_CITE.finditer(head):
        for label in _expand_citation_payload(match.group(1)):
            if label in by_label and label not in seen:
                seen.add(label)
                ranked.append(label)
            if len(ranked) >= max_items:
                break
        if len(ranked) >= max_items:
            break

    if len(ranked) < max_items:
        for entry in entries:
            if entry.label not in seen:
                ranked.append(entry.label)
                seen.add(entry.label)
            if len(ranked) >= max_items:
                break

    out: list[dict[str, str]] = []
    for label in ranked[:max_items]:
        out.append(
            {
                "reference_text": by_label[label].text,
                "summary_zh": (
                    f"候选相关文献：正文前部出现引用 [{label}]，此处仅列出可追溯条目；"
                    "与本文的具体关系需 Codex 在最终中文精读报告中结合引言/相关工作解释。"
                ),
            }
        )
    return out
