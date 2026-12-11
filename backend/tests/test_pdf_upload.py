import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx
import pymupdf

from app.core.config import Settings
from app.main import app
from app.services.chunking import DocumentChunk
from app.services.pdf_processing import extract_and_chunk_pdf


def create_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "This is searchable course material.")
    pdf_bytes = document.tobytes()
    document.close()
    return pdf_bytes


class PDFUploadTests(unittest.IsolatedAsyncioTestCase):
    async def test_upload_extracts_and_stores_pdf(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            settings = Settings(
                upload_dir=Path(temp_dir),
                chroma_dir=Path(temp_dir) / "chroma",
                chunk_size=12,
                chunk_overlap=2,
            )
            notebook_id = uuid4()

            with (
                patch("app.api.routes.get_settings", return_value=settings),
                patch("app.api.routes.NotebookStore") as notebook_factory,
                patch("app.api.routes.GeminiService") as gemini_factory,
                patch("app.api.routes.VectorStore") as vector_store_factory,
            ):
                notebook_factory.return_value.get.return_value = object()
                gemini_factory.return_value.embed_documents.side_effect = (
                    lambda texts: [[0.1, 0.2] for _ in texts]
                )
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                ) as client:
                    response = await client.post(
                        f"/api/notebooks/{notebook_id}/documents",
                        files={
                            "file": (
                                "lecture.pdf",
                                create_pdf(),
                                "application/pdf",
                            )
                        },
                    )

            self.assertEqual(response.status_code, 201)
            (
                vector_store_factory.return_value.__enter__.return_value.add_chunks
                .assert_called_once()
            )
            payload = response.json()
            self.assertEqual(payload["notebook_id"], str(notebook_id))
            self.assertEqual(payload["filename"], "lecture.pdf")
            self.assertEqual(payload["page_count"], 1)
            self.assertGreater(payload["chunk_count"], 1)
            stored_pdf = (
                Path(temp_dir)
                / str(notebook_id)
                / f"{payload['document_id']}.pdf"
            )
            self.assertTrue(stored_pdf.is_file())

    def test_native_chunker_can_be_selected_without_langchain(self):
        native_chunk = DocumentChunk(
            text="Native chunk",
            page_number=1,
            chunk_index=0,
        )
        with (
            patch(
                "app.services.pdf_processing.chunk_pages",
                return_value=[native_chunk],
            ) as native_chunker,
            patch(
                "app.services.pdf_processing.chunk_pages_with_langchain",
            ) as langchain_chunker,
        ):
            page_count, chunks = extract_and_chunk_pdf(
                create_pdf(),
                chunk_size=12,
                chunk_overlap=2,
                use_langchain_chunking=False,
            )

        self.assertEqual(page_count, 1)
        self.assertEqual(chunks, [native_chunk])
        native_chunker.assert_called_once()
        langchain_chunker.assert_not_called()

    async def test_rejects_non_pdf_extension(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            settings = Settings(upload_dir=Path(temp_dir))
            with (
                patch("app.api.routes.get_settings", return_value=settings),
                patch("app.api.routes.NotebookStore") as notebook_factory,
            ):
                notebook_factory.return_value.get.return_value = object()
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                ) as client:
                    response = await client.post(
                        f"/api/notebooks/{uuid4()}/documents",
                        files={"file": ("notes.txt", b"not a PDF", "text/plain")},
                    )

            self.assertEqual(response.status_code, 415)

    async def test_rejects_invalid_pdf_content(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            settings = Settings(upload_dir=Path(temp_dir))
            with (
                patch("app.api.routes.get_settings", return_value=settings),
                patch("app.api.routes.NotebookStore") as notebook_factory,
            ):
                notebook_factory.return_value.get.return_value = object()
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                ) as client:
                    response = await client.post(
                        f"/api/notebooks/{uuid4()}/documents",
                        files={
                            "file": (
                                "lecture.pdf",
                                b"not a PDF",
                                "application/pdf",
                            )
                        },
                    )

            self.assertEqual(response.status_code, 422)

    async def test_embedding_configuration_error_is_reported(self):
        from app.services.gemini import GeminiServiceError

        with tempfile.TemporaryDirectory() as temp_dir:
            settings = Settings(
                upload_dir=Path(temp_dir),
                chroma_dir=Path(temp_dir) / "chroma",
            )
            with (
                patch("app.api.routes.get_settings", return_value=settings),
                patch("app.api.routes.NotebookStore") as notebook_factory,
                patch(
                    "app.api.routes.GeminiService",
                    side_effect=GeminiServiceError("GEMINI_API_KEY is missing."),
                ),
                patch("app.api.routes.VectorStore") as vector_store_factory,
            ):
                notebook_factory.return_value.get.return_value = object()
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                ) as client:
                    response = await client.post(
                        f"/api/notebooks/{uuid4()}/documents",
                        files={
                            "file": (
                                "lecture.pdf",
                                create_pdf(),
                                "application/pdf",
                            )
                        },
                    )

            self.assertEqual(response.status_code, 503)
            self.assertIn("GEMINI_API_KEY", response.json()["detail"])
            vector_store_factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
