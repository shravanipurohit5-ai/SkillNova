"""Text extraction from uploaded study documents (PDF / TXT).

PDF extraction uses PyPDF (free, pure Python, local only) and keeps a
1-based page number per page so answers can cite sources. TXT files are
decoded as UTF-8 (BOM-tolerant) with a latin-1 fallback for legacy notes.
"""

from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.rag.exceptions import InvalidDocumentError


def extract_pdf(data: bytes) -> list[tuple[int | None, str]]:
    """Return ``[(page_number, page_text), ...]`` for PDF bytes."""
    try:
        reader = PdfReader(BytesIO(data))
        pages: list[tuple[int | None, str]] = []
        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append((index, text))
    except (PdfReadError, ValueError, OSError) as exc:
        raise InvalidDocumentError(
            "This PDF could not be read. It may be corrupt or not a real PDF file."
        ) from exc
    return pages


def extract_txt(data: bytes) -> list[tuple[int | None, str]]:
    """Return a single ``[(None, text)]`` page for TXT bytes."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Never reject a legacy-encoded text file outright; latin-1 maps
        # every byte, so decoding cannot fail (rare non-UTF-8 glyphs may
        # display imperfectly, but the document stays usable).
        text = data.decode("latin-1")
    return [(None, text)]


def extract_text(
    suffix: str, data: bytes
) -> list[tuple[int | None, str]]:
    """Dispatch extraction by lower-cased file suffix (``.pdf``/``.txt``)."""
    if suffix == ".pdf":
        return extract_pdf(data)
    if suffix == ".txt":
        return extract_txt(data)
    raise InvalidDocumentError(f"Unsupported file type '{suffix}'.")
