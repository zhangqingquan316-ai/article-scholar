from __future__ import annotations

import re


_GLUE_SPLIT = re.compile(
    r"(?<=[A-Za-z\u4e00-\u9fff\]\)」』。.!！?？,，;；:…])\s+"
    r"(?=\d{1,2}\s+[A-Za-z\u4e00-\u9fff][^\n\d]{8,})"
)


def expand_glued_section_headings(raw: str) -> str:
    """Insert newlines before ``\\d TitleCase…`` glued onto previous sentence (PyMuPDF quirk).

    Conservative: left char must look like prose/citation punctuation/end; lookahead requires
    plausible section title (>8 graphemes, not starting with digits).
    """

    t = raw.replace("\r\n", "\n").replace("\r", "\n")
    return _GLUE_SPLIT.sub("\n", t)


def normalize_text(raw: str) -> str:
    """Cheap cleanup; column-order reconstruction explicitly deferred."""

    t = raw.replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def _find_after_labels(text_head: str) -> tuple[int | None, str]:
    """Return start index within text_head for Abstract/摘要 if found."""

    head = text_head[:12000]

    zh = head.find("摘要")
    zh_i = zh if zh != -1 else None

    m_en = re.search(r"\babstract\b", head, flags=re.I)
    en_i = m_en.start() if m_en else None

    cand = [(i, "zh") for i in [zh_i] if i is not None] + [(i, "en") for i in [en_i] if i is not None]

    if not cand:
        return None, ""

    cand.sort(key=lambda x: x[0])
    return cand[0][0], cand[0][1]


def heuristic_abstract(full_normalized: str) -> tuple[str | None, str]:
    """Return ``(blob_or_None, auditor_note_zh)``."""

    s = full_normalized
    idx, lang = _find_after_labels(s)
    if idx is None:
        return None, "前 12000 字符内未发现 Abstract / 摘要标记。"

    scan = s[idx : idx + 9000]

    lab = r"(?mi)^(abstract|summary|摘要)\b\s*[:：]?\s*$"
    scan = re.sub(lab, "", scan, count=1).lstrip("\n")

    lower_full = scan.lower()
    end_rel = len(scan)
    for pat in [
        r"\n\s*\d\s*[\.\．]\s*introduction\b",
        r"\n\s*introduction\b",
        r"\n\s*i\.?\s*introduction\b",
        r"\n\s*\d\s*[\.\．]\s*引言",
        r"\n\s*引言\b",
        r"\nkeywords\b",
        r"\n关键字",
        r"\n关键词",
        r"\nist index terms\b",
        r"\nccscode\b",
    ]:
        m = re.search(pat, scan, flags=re.I)
        if m and 10 < m.start() < end_rel:
            end_rel = m.start()

    blob = scan[:end_rel].strip()

    note = (
        "启发式窗口：摘要→Introduction/关键词。"
        + (f" 起点语言={lang}。" if lang else "")
    )

    max_len = 8000
    if len(blob) > max_len:
        blob = blob[:max_len] + "\n…（截取）…"

    if len(blob) < 40:
        return None, note + " 截断结果过短，视为不可靠。"

    return blob, note


def excerpt_body_head(full_normalized: str, *, skip_substring: str | None = None, max_chars: int = 2800) -> str:
    """Document head excerpt for §D single-chapter scaffold."""

    t = full_normalized
    if skip_substring and skip_substring in t:
        t = t[t.find(skip_substring) + len(skip_substring) :]
    head = re.sub(r"^\s*\n+", "", t).strip()
    if len(head) > max_chars:
        return head[:max_chars] + "\n…（截取）…"
    return head
