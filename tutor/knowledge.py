"""A project's knowledge files: add (Markdown, text or PDF), list, remove.

PDFs are converted to Markdown once, at upload (one "## Page N" section per page), so the RAG code
only ever reads text. File names become citation ids, so they are reduced to safe characters.
"""

import io
import re
from pathlib import Path

from pypdf import PdfReader

ACCEPTED_TYPES = ["md", "txt", "pdf"]


def safe_stem(filename: str) -> str:
    """'Course rules (v2).pdf' -> 'Course_rules_v2': only word characters, dots and dashes."""
    stem = re.sub(r"[^\w.-]+", "_", Path(filename).stem).strip("._")
    return stem or "document"


def pdf_to_markdown(data: bytes, title: str) -> str:
    pages = []
    for number, page in enumerate(PdfReader(io.BytesIO(data)).pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"## Page {number}\n\n{text}")
    if not pages:
        raise ValueError("No text found in this PDF (it may be a scanned image).")
    return f"# {title}\n\n" + "\n\n".join(pages)


def add_file(folder: Path, filename: str, data: bytes) -> Path:
    """Save an uploaded file as .md/.txt, never overwriting an existing one."""
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in ACCEPTED_TYPES:
        raise ValueError(f"Unsupported file type .{ext}: use {', '.join(ACCEPTED_TYPES)}.")
    stem = safe_stem(filename)
    if ext == "pdf":
        text, ext = pdf_to_markdown(data, Path(filename).stem), "md"
    else:
        text = data.decode("utf-8-sig", errors="replace")
    folder.mkdir(parents=True, exist_ok=True)
    path, n = folder / f"{stem}.{ext}", 1
    while path.exists():
        n += 1
        path = folder / f"{stem}-{n}.{ext}"
    path.write_text(text, encoding="utf-8")
    return path


def list_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*") if p.suffix in (".md", ".txt")) if folder.exists() else []


def remove_file(folder: Path, name: str):
    path = (folder / name).resolve()
    if path.parent != folder.resolve():  # never follow a name outside the project folder
        raise ValueError(f"Invalid file name: {name}")
    path.unlink(missing_ok=True)


def signature(folder: Path) -> tuple:
    """Changes whenever a file is added, removed or edited: used as the index cache key."""
    return tuple((p.name, p.stat().st_mtime_ns) for p in list_files(folder))
