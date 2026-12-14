"""Text chunking for the RAG pipeline.

Splits extracted document text into overlapping, page-aware chunks of
roughly ``chunk_size`` characters. Page numbers are preserved so answers
can cite ``document name, page N``.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    """One retrievable piece of a document."""

    text: str
    page: int | None  # 1-based PDF page; None for TXT files


def _normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def _split_page(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Sliding-window split of one page; cuts at whitespace when possible."""
    if len(text) <= chunk_size:
        return [text] if text else []

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            # Prefer cutting at the last whitespace inside the window so
            # words are not split in the middle (unless that would make
            # the chunk tiny, e.g. one very long token/URL).
            cut = text.rfind(" ", start, end)
            if cut > start + chunk_size // 2:
                end = cut
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        # Next window overlaps the tail of this chunk; always progress.
        nxt = end - overlap
        start = nxt if nxt > start else end
    return chunks


def chunk_pages(
    pages: list[tuple[int | None, str]],
    *,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[TextChunk]:
    """Chunk ``[(page_number, page_text), ...]`` into ``TextChunk`` objects."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size.")

    chunks: list[TextChunk] = []
    for page, raw_text in pages:
        text = _normalize(raw_text)
        if not text:
            continue
        for piece in _split_page(text, chunk_size, overlap):
            chunks.append(TextChunk(text=piece, page=page))
    return chunks
