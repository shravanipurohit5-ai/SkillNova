"""Offline unit tests for the RAG module (no Ollama server needed).

Run from the ``backend/`` folder (so ``app`` is importable):

    python -m unittest discover -s ../tests -p "test_rag.py" -v

The Ollama client is faked with deterministic hashing embeddings; a
separate live check against the real local Ollama covers generation.
"""

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from app.core.config import Settings
from app.rag import service as rag_service
from app.rag.chunking import chunk_pages
from app.rag.exceptions import (
    DocumentTooLargeError,
    InvalidDocumentError,
    NoDocumentsError,
    UnsupportedFileError,
)
from app.rag.extraction import extract_pdf
from app.rag.service import RagService


def _pdf_with_text(lines: list[str]) -> bytes:
    """Build a minimal but valid one-page PDF containing ``lines``."""
    content_lines = ["BT /F1 24 Tf 72 720 Td 14 TL"]
    for line in lines:
        escaped = line.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
        content_lines.append(f"({escaped}) Tj T*")
    content_lines.append("ET")
    stream = "\n".join(content_lines).encode("ascii")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode()
        + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_start = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_start}\n%%EOF"
    ).encode()
    return bytes(out)


class _FakeOllamaClient:
    """Deterministic stand-in for OllamaRagClient (hash → vector)."""

    last_user_prompt = ""

    def embed_texts(self, texts, *, is_query):
        vectors = []
        for text in texts:
            seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)
            rng = np.random.default_rng(seed)
            vector = rng.standard_normal(8).astype("float32")
            vectors.append(vector / np.linalg.norm(vector))
        return np.asarray(vectors, dtype="float32")

    def chat(self, *, system_prompt, user_prompt, model=None):
        _FakeOllamaClient.last_user_prompt = user_prompt
        return "Grounded answer from the notes."

    def check_status(self):
        return {
            "available": True,
            "embedding_model": "fake-embed",
            "model": "fake-llm",
            "installed_models": ["fake-embed", "fake-llm"],
            "message": "ok",
        }


class ChunkingTests(unittest.TestCase):
    def test_chunks_are_page_aware_and_bounded(self):
        chunks = chunk_pages(
            [(1, "Photosynthesis " * 100), (2, "Gravity.")],
            chunk_size=200,
            overlap=40,
        )
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(len(c.text) <= 200 for c in chunks))
        self.assertEqual(chunks[-1].page, 2)

    def test_short_text_is_one_chunk(self):
        chunks = chunk_pages([(None, "hello world")], chunk_size=1000, overlap=150)
        self.assertEqual(chunks, [chunks[0]])
        self.assertEqual(chunks[0].text, "hello world")
        self.assertIsNone(chunks[0].page)


class ExtractionTests(unittest.TestCase):
    def test_pdf_extraction_keeps_page_text(self):
        pages = extract_pdf(_pdf_with_text(["Gravity pulls objects toward Earth"]))
        self.assertEqual(pages[0][0], 1)
        self.assertIn("Gravity pulls", pages[0][1])

    def test_corrupt_pdf_is_rejected(self):
        with self.assertRaises(InvalidDocumentError):
            extract_pdf(b"%PDF- garbage")


class RagServiceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        settings = Settings(
            rag_data_dir=self._tmp.name,
            rag_chunk_size=200,
            rag_chunk_overlap=40,
            rag_max_upload_bytes=10_000,
        )
        with patch.object(
            rag_service, "OllamaRagClient", lambda s: _FakeOllamaClient()
        ):
            self.service = RagService(settings)

    def test_txt_ingest_and_ask_returns_sources(self):
        doc = self.service.ingest(
            "biology notes.txt",
            ("Photosynthesis is how plants make food using sunlight. " * 10).encode(),
        )
        self.assertEqual(doc["file_type"], "txt")
        self.assertGreater(doc["chunk_count"], 1)

        result = self.service.ask(question="What is photosynthesis?")
        self.assertEqual(result["answer"], "Grounded answer from the notes.")
        self.assertTrue(result["sources"])
        self.assertEqual(result["sources"][0]["document_name"], "biology notes.txt")
        self.assertIn("Photosynthesis", _FakeOllamaClient.last_user_prompt)

    def test_pdf_ingest_cites_page(self):
        doc = self.service.ingest(
            "physics.pdf", _pdf_with_text(["Gravity pulls objects toward Earth"])
        )
        self.assertEqual(doc["page_count"], 1)
        result = self.service.ask(question="What does gravity do?")
        self.assertEqual(result["sources"][0]["page"], 1)
        self.assertEqual(result["sources"][0]["document_name"], "physics.pdf")

    def test_unsupported_empty_and_oversized_files(self):
        with self.assertRaises(UnsupportedFileError):
            self.service.ingest("slides.docx", b"not a docx")
        with self.assertRaises(InvalidDocumentError):
            self.service.ingest("empty.txt", b"  \n ")
        with self.assertRaises(InvalidDocumentError):
            self.service.ingest("fake.pdf", b"not really a pdf")
        with self.assertRaises(DocumentTooLargeError):
            self.service.ingest("big.txt", b"x " * 6000)
        # Text-less (e.g. scanned/image-only) PDF: rejected, not indexed.
        with self.assertRaises(InvalidDocumentError):
            self.service.ingest("blank.pdf", _pdf_with_text([]))

    def test_ask_without_documents_and_delete(self):
        with self.assertRaises(NoDocumentsError):
            self.service.ask(question="Anything?")
        doc = self.service.ingest("notes.txt", b"Some study notes about cells.")
        self.assertTrue(self.service.delete_document(doc["document_id"]))
        self.assertEqual(self.service.list_documents(), [])
        self.assertFalse(self.service.delete_document("missing-id"))


if __name__ == "__main__":
    unittest.main()
