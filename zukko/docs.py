"""Read text out of documents the user names: txt, md, csv, pdf (pypdf), docx (stdlib)."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

TEXT_EXT = {".txt", ".md", ".csv", ".log", ".json", ".py", ".html"}
DOC_EXT = TEXT_EXT | {".pdf", ".docx"}
MAX_CHARS = 20000


def extract(path) -> str:
    p = Path(path)
    ext = p.suffix.lower()
    if ext in TEXT_EXT:
        return p.read_text(encoding="utf-8", errors="replace")[:MAX_CHARS]
    if ext == ".docx":
        with zipfile.ZipFile(str(p)) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="replace")
        xml = re.sub(r"</w:p>", "\n", xml)
        return re.sub(r"<[^>]+>", "", xml)[:MAX_CHARS]
    if ext == ".pdf":
        from pypdf import PdfReader  # optional dependency
        reader = PdfReader(str(p))
        out = []
        for i, page in enumerate(reader.pages[:30]):
            out.append("[%d] %s" % (i + 1, page.extract_text() or ""))
            if sum(len(x) for x in out) > MAX_CHARS:
                break
        return "\n".join(out)[:MAX_CHARS]
    raise ValueError("unsupported")


def local_summary(text: str, sentences: int = 3) -> str:
    """No-AI fallback: first sentences + size."""
    clean = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+", clean)
    return " ".join(parts[:sentences])[:600]
