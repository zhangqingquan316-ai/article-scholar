"""Extract theorem / proposition / algorithm blocks from normalized PDF text."""

from __future__ import annotations

import re

_THEOREM_HEAD = re.compile(
    r"(?m)^(Theorem|Corollary|Lemma|Proposition|Algorithm|Remark)\s+"
    r"([0-9][0-9A-Za-z.\-]*)\.?\s*(.*)$"
)
_PROOF_HEAD = re.compile(r"(?m)^\s*Proof\.?\s*$", re.I)
_NEXT_BLOCK = re.compile(
    r"(?m)^(Theorem|Corollary|Lemma|Proposition|Algorithm|Remark|Figure|Table)\s+[0-9]"
)

_KIND_ZH = {
    "Theorem": "定理",
    "Corollary": "推论",
    "Lemma": "引理",
    "Proposition": "命题",
    "Algorithm": "算法",
    "Remark": "注",
}


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _slice_until_next_block(text: str, start: int, *, max_chars: int) -> str:
    m = _NEXT_BLOCK.search(text, start + 1)
    end = m.start() if m else len(text)
    chunk = text[start:end].strip()
    if len(chunk) > max_chars:
        chunk = chunk[:max_chars] + "…"
    return chunk


def _proof_excerpt(block_text: str, *, max_chars: int = 2_400) -> tuple[str | None, bool]:
    m = _PROOF_HEAD.search(block_text)
    if not m:
        return None, False
    proof_body = block_text[m.end() :].strip()
    if not proof_body:
        return None, False
    # cut at next theorem-like line inside proof tail
    m2 = _NEXT_BLOCK.search(proof_body)
    if m2:
        proof_body = proof_body[: m2.start()].strip()
    proof_body = _clean(proof_body)
    if len(proof_body) > max_chars:
        proof_body = proof_body[:max_chars] + "…"
    return proof_body or None, True


def extract_named_blocks(full_text: str, *, max_items: int = 12) -> list[dict]:
    """Return structured theorem-like blocks (shared by evidence JSON and CLI draft)."""

    lines = full_text.splitlines()
    found: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for i, line in enumerate(lines):
        m = _THEOREM_HEAD.match(line.strip())
        if not m:
            continue
        kind = m.group(1)
        number = m.group(2).rstrip(".")
        key = (kind, number)
        if key in seen:
            continue
        seen.add(key)

        block_start = sum(len(lines[j]) + 1 for j in range(i))
        block_text = _slice_until_next_block(full_text, block_start, max_chars=6_000)
        statement_excerpt = _clean(" ".join(lines[i : min(i + 12, len(lines))]))[:900]
        proof_excerpt, has_proof = _proof_excerpt(block_text)

        found.append(
            {
                "kind": kind,
                "kind_zh": _KIND_ZH.get(kind, kind),
                "number": number,
                "heading_line": line.strip()[:240],
                "statement_excerpt": statement_excerpt,
                "proof_excerpt": proof_excerpt,
                "has_proof_in_text": has_proof,
            }
        )
        if len(found) >= max_items:
            break
    return found


def build_core_theorem_briefs(full_text_norm: str, *, max_items: int = 12) -> dict:
    """``meta.evidence.core_theorems`` — structure for Codex C 节（非终稿粘贴块）。"""

    items = extract_named_blocks(full_text_norm, max_items=max_items)
    if items:
        note = (
            f"已从正文识别 {len(items)} 个定理/命题/算法标题；"
            "终稿 C 节对每个列入项须写：陈述、中文证明、#### 解析说明（含义与意义）。"
            "勿设「可检验主张」小节。"
        )
    else:
        note = (
            "未稳定识别 Theorem/Corollary/Lemma/Proposition/Algorithm 标题；"
            "终稿 C 节可据正文节选核心公式或算法步骤，仍须含解析说明；"
            "勿设「可检验主张」小节。"
        )
    return {
        "count": len(items),
        "items": items,
        "codex_section_note_zh": note,
    }
