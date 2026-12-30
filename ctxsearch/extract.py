"""Turn a file into plain text. Add a new format by adding one function."""
from pathlib import Path


def _pdf(path: Path) -> str:
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return "\n\n".join((page.extract_text() or "") for page in pdf.pages)


def _docx(path: Path) -> str:
    import docx
    return "\n".join(p.text for p in docx.Document(str(path)).paragraphs)


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


EXTRACTORS = {".pdf": _pdf, ".docx": _docx, ".txt": _text, ".md": _text}


def supported(path: Path) -> bool:
    return path.suffix.lower() in EXTRACTORS


def extract_text(path: Path) -> str:
    return EXTRACTORS[path.suffix.lower()](path)
