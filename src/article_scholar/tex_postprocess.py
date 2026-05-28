"""Post-process Pandoc ``report.tex`` for figure placement and E-section float barriers."""

from __future__ import annotations

import re


def postprocess_report_tex(tex: str) -> str:
    """Apply [H] figure placement and FloatBarrier after figures in section E."""

    tex = re.sub(r"\\begin\{figure\}(\[[^\]]*\])?", r"\\begin{figure}[H]", tex)

    sec_e = re.search(r"\\section\{E\.", tex)
    if not sec_e:
        return tex

    sec_h = re.search(r"\\section\{H\.", tex)
    end = sec_h.start() if sec_h else len(tex)
    head, e_body, tail = tex[: sec_e.start()], tex[sec_e.start() : end], tex[end:]

    e_body = re.sub(
        r"(\\end\{figure\}\s*\n)",
        r"\1\\FloatBarrier\n\\vspace{0.35em}\n",
        e_body,
    )
    return head + e_body + tail
