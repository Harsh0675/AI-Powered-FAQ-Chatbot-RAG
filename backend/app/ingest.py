import io

from docx import Document as DocxDocument
from pypdf import PdfReader

ALLOWED = (".pdf", ".docx", ".txt", ".md")


def extract_pages(filename: str, data: bytes) -> list[tuple[int | None, str]]:
    """Return (page_number, text) pairs. Only PDFs have page numbers."""
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        return [(i, page.extract_text() or "") for i, page in enumerate(reader.pages, 1)]
    if name.endswith(".docx"):
        doc = DocxDocument(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            parts += [" | ".join(c.text for c in row.cells) for row in table.rows]
        return [(None, "\n".join(parts))]
    return [(None, data.decode("utf-8-sig"))]


def chunk_text(text: str, size: int = 120, overlap: int = 30) -> list[str]:
    words = text.split()
    chunks = []
    for start in range(0, len(words), size - overlap):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks
