import io

from docx import Document as DocxDocument
from pypdf import PdfReader

from . import llm

ALLOWED = (".pdf", ".docx", ".txt", ".md", ".png", ".jpg", ".jpeg")


class Rejected(ValueError):
    """A problem worth explaining to the uploader."""


def _ocr(settings, image: bytes, name: str) -> str:
    if not settings.llm_ready:
        raise Rejected("This looks scanned. Reading scans needs LLM_API_KEY and a vision-capable LLM_MODEL.")
    mime = "image/png" if name.lower().endswith(".png") else "image/jpeg"
    return llm.read_image(settings, image, mime)


def extract_pages(filename: str, data: bytes, settings) -> list[tuple[int | None, str]]:
    """Return (page_number, text) pairs. Only PDFs have page numbers."""
    name = filename.lower()
    if name.endswith((".png", ".jpg", ".jpeg")):
        return [(None, _ocr(settings, data, name))]
    if name.endswith(".pdf"):
        pages, scanned = [], 0
        for number, page in enumerate(PdfReader(io.BytesIO(data)).pages, 1):
            text = page.extract_text() or ""
            if not text.strip() and page.images:
                scanned += 1
                if scanned > settings.max_ocr_pages:
                    raise Rejected(f"More than {settings.max_ocr_pages} scanned pages. Split the file.")
                image = max(page.images, key=lambda i: len(i.data))
                text = _ocr(settings, image.data, image.name)
            pages.append((number, text))
        return pages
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
