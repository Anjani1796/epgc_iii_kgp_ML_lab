from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bs4 import BeautifulSoup
from docx import Document as DocxDocument


@dataclass
class ParsedSection:
    page_or_section: str
    text: str


SUPPORTED = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".html": "text/html",
    ".htm": "text/html",
    ".csv": "text/csv",
    ".txt": "text/plain",
}

UNSUPPORTED = {".fig", ".psd", ".mp4", ".mov", ".avi", ".exe", ".dll", ".bat", ".sh"}


def detect_mime(path: Path) -> str | None:
    return SUPPORTED.get(path.suffix.lower())


def is_unsupported(path: Path) -> bool:
    return path.suffix.lower() in UNSUPPORTED


def parse_file(path: Path) -> tuple[list[ParsedSection], str | None]:
    """Return sections and optional quarantine reason."""
    suffix = path.suffix.lower()
    if suffix in UNSUPPORTED:
        return [], f"UNSUPPORTED_FORMAT:{suffix}"
    if suffix == ".pdf":
        return _parse_pdf(path)
    if suffix == ".docx":
        return _parse_docx(path), None
    if suffix in {".html", ".htm"}:
        return _parse_html(path), None
    if suffix == ".csv":
        return _parse_csv(path), None
    if suffix == ".txt":
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            return [], "EMPTY_FILE"
        return [ParsedSection("body", text)], None
    return [], f"UNSUPPORTED_FORMAT:{suffix}"


def _parse_pdf(path: Path) -> tuple[list[ParsedSection], str | None]:
    import fitz

    doc = fitz.open(path)
    sections: list[ParsedSection] = []
    for i, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        if text:
            sections.append(ParsedSection(f"page-{i}", text))
    doc.close()
    if not sections:
        return [], "OCR_REQUIRED"
    return sections, None


def _parse_docx(path: Path) -> list[ParsedSection]:
    doc = DocxDocument(str(path))
    sections: list[ParsedSection] = []
    current_heading = "intro"
    buf: list[str] = []
    for para in doc.paragraphs:
        style = (para.style.name or "") if para.style else ""
        text = para.text.strip()
        if not text:
            continue
        if "Heading" in style:
            if buf:
                sections.append(ParsedSection(current_heading, "\n".join(buf)))
                buf = []
            current_heading = text[:80]
            buf.append(text)
        else:
            buf.append(text)
    if buf:
        sections.append(ParsedSection(current_heading, "\n".join(buf)))
    return sections


def _parse_html(path: Path) -> list[ParsedSection]:
    soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "lxml")
    for tag in soup(["script", "style"]):
        tag.decompose()
    sections: list[ParsedSection] = []
    for i, block in enumerate(soup.find_all(["h1", "h2", "h3", "p", "li"]), start=1):
        text = block.get_text(" ", strip=True)
        if text:
            sections.append(ParsedSection(f"section-{i}", text))
    if not sections:
        text = soup.get_text(" ", strip=True)
        if text:
            sections.append(ParsedSection("body", text))
    return sections


def _parse_csv(path: Path) -> list[ParsedSection]:
    import pandas as pd

    df = pd.read_csv(path)
    text = df.to_csv(index=False)
    return [ParsedSection("table", text)]


def normalize_text(text: str) -> str:
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)
