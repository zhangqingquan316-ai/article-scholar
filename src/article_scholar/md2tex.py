"""MD → TeX (Pandoc) and optional xelatex compile for an output package."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from article_scholar.output_naming import REPORT_MD_NAME, REPORT_TEX_NAME
from article_scholar.tex_postprocess import postprocess_report_tex


def _repo_templates(root: Path) -> Path:
    return root / "templates"


def _repo_filters(root: Path) -> Path:
    return root / "filters"


def build_report_tex(
    package_dir: Path,
    *,
    repo_root: Path,
    pandoc: str | None = None,
) -> tuple[Path, Path]:
    """Generate ``report.tex`` from ``report.md``; write log to ``build/md2tex.log``."""

    package_dir = package_dir.resolve()
    md_path = package_dir / REPORT_MD_NAME
    tex_path = package_dir / REPORT_TEX_NAME
    build_dir = package_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    log_path = build_dir / "md2tex.log"

    lines: list[str] = []
    if not md_path.is_file():
        msg = f"缺少 {REPORT_MD_NAME}；请先由 Codex 撰写终稿。"
        log_path.write_text(msg + "\n", encoding="utf-8")
        raise FileNotFoundError(msg)

    pandoc_bin = pandoc or shutil.which("pandoc")
    template = _repo_templates(repo_root) / "article-scholar-ctex.tex"
    lua_filter = _repo_filters(repo_root) / "figure-layout.lua"

    if not pandoc_bin:
        msg = (
            "未找到 pandoc。请先安装：winget install JohnMacFarlane.Pandoc\n"
            "安装后重新打开终端，再运行：article-scholar build-tex <package_dir>"
        )
        log_path.write_text(msg + "\n", encoding="utf-8")
        raise RuntimeError(msg)
    if not template.is_file():
        msg = f"缺少 Pandoc 模板：{template}"
        log_path.write_text(msg + "\n", encoding="utf-8")
        raise RuntimeError(msg)

    cmd = [
        pandoc_bin,
        str(md_path),
        "-o",
        str(tex_path),
        "--standalone",
        f"--template={template}",
        "--resource-path",
        str(package_dir),
    ]
    if lua_filter.is_file():
        cmd.extend(["--lua-filter", str(lua_filter)])
    lines.append("$ " + " ".join(cmd))
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(package_dir),
        check=False,
    )
    lines.append(proc.stdout or "")
    if proc.stderr:
        lines.append(proc.stderr)
    if proc.returncode != 0:
        lines.append(f"pandoc exit {proc.returncode}")
        log_path.write_text("\n".join(lines), encoding="utf-8")
        raise RuntimeError(f"pandoc failed (see {log_path})")

    raw = tex_path.read_text(encoding="utf-8")
    processed = postprocess_report_tex(raw)
    tex_path.write_text(processed, encoding="utf-8")
    lines.append("postprocess: figure[H] + FloatBarrier in section E")
    lines.append(f"Wrote {tex_path} ({tex_path.stat().st_size} bytes)")
    log_path.write_text("\n".join(lines), encoding="utf-8")
    return tex_path, log_path


def compile_report_pdf(package_dir: Path, *, xelatex: str | None = None) -> tuple[Path, Path]:
    """Run xelatex twice in ``package_dir``; aux in ``build/``."""

    package_dir = package_dir.resolve()
    tex_path = package_dir / REPORT_TEX_NAME
    pdf_path = package_dir / "report.pdf"
    build_dir = package_dir / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    log_path = build_dir / "xelatex.log"

    if not tex_path.is_file():
        raise FileNotFoundError(f"缺少 {REPORT_TEX_NAME}；先运行 build-tex")

    xelatex_bin = xelatex or shutil.which("xelatex")
    if not xelatex_bin:
        msg = "未找到 xelatex；请安装 TeX Live 并确保 xelatex 在 PATH 中"
        log_path.write_text(msg + "\n", encoding="utf-8")
        raise RuntimeError(msg)

    lines: list[str] = []
    for _ in range(2):
        cmd = [
            xelatex_bin,
            "-interaction=nonstopmode",
            "-output-directory",
            str(build_dir),
            str(tex_path.name),
        ]
        lines.append("$ " + " ".join(cmd))
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(package_dir),
            check=False,
        )
        lines.append(proc.stdout or "")
        if proc.stderr:
            lines.append(proc.stderr)
        if proc.returncode != 0:
            log_path.write_text("\n".join(lines), encoding="utf-8")
            raise RuntimeError(f"xelatex failed (see {log_path})")

    built = build_dir / "report.pdf"
    if built.is_file():
        if pdf_path.exists():
            pdf_path.unlink()
        built.replace(pdf_path)

    log_path.write_text("\n".join(lines), encoding="utf-8")
    return pdf_path, log_path
