from __future__ import annotations

import hashlib
import uuid
from pathlib import Path


def ingest_pdf(repo_root: Path, pdf_source: Path) -> tuple[str, Path, str]:
    """Validate PDF and prepare a run id (no ``runs/`` directory).

    Returns ``(run_id, resolved_pdf_path, sha256_hex)``
    """

    pdf_source = pdf_source.expanduser().resolve()
    if not pdf_source.is_file():
        cwd = Path.cwd()
        hints: list[str] = []
        candidate_root = cwd / pdf_source.name
        if candidate_root.is_file():
            hints.append(
                "仓库根目录下存在同名文件，可尝试直接使用该路径："
                f"{candidate_root.as_posix()}"
            )
        candidate_inputs = cwd / "inputs" / pdf_source.name
        if candidate_inputs.is_file():
            hints.append(
                "检测到默认入库目录中存在同名 PDF，推荐使用："
                f"`inputs\\{pdf_source.name}`（相对于当前 cwd）或 "
                f"{candidate_inputs.as_posix()}。"
            )
        hint_txt = ("\n".join(hints)) if hints else ""
        suffix = f"\n{hint_txt}" if hint_txt else ""
        raise FileNotFoundError(
            "PDF 不存在或不是一个文件。\n"
            f"解析后的绝对路径: {pdf_source}\n"
            f"当前工作目录 cwd: {cwd.as_posix()}\n"
            "说明：你给的是相对路径时，会先按当前终端目录拼成完整路径。\n"
            "若你把论文放在仓库的 inputs 子目录，请务必写成 inputs\\文件名.pdf。"
            f"{suffix}"
        )
    if pdf_source.suffix.lower() != ".pdf":
        raise ValueError("Input must end with .pdf")

    (repo_root / "reports").mkdir(parents=True, exist_ok=True)

    run_id = uuid.uuid4().hex[:12]
    sha = hashlib.sha256(pdf_source.read_bytes()).hexdigest()
    return run_id, pdf_source, sha
