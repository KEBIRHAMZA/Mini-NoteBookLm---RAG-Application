import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx

from app.core.config import Settings
from app.database.vector_store import StoredDocument
from app.main import app


class NotebookApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_notebook_crud_and_delete_cleanup(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            settings = Settings(
                sqlite_path=Path(temp_dir) / "notebooks.db",
                upload_dir=Path(temp_dir) / "uploads",
                chroma_dir=Path(temp_dir) / "chroma",
            )
            with (
                patch("app.api.routes.get_settings", return_value=settings),
                patch("app.database.notebooks.get_settings", return_value=settings),
                patch("app.database.chat_history.get_settings", return_value=settings),
                patch("app.api.routes.VectorStore") as vector_store_factory,
            ):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                ) as client:
                    created = await client.post(
                        "/api/notebooks",
                        json={"name": "  Biology  "},
                    )
                    notebook_id = created.json()["notebook_id"]
                    renamed = await client.patch(
                        f"/api/notebooks/{notebook_id}",
                        json={"name": "Cell Biology"},
                    )
                    listed = await client.get("/api/notebooks")
                    deleted = await client.delete(
                        f"/api/notebooks/{notebook_id}"
                    )
                    after_delete = await client.get("/api/notebooks")

            self.assertEqual(created.status_code, 201)
            self.assertEqual(created.json()["name"], "Biology")
            self.assertEqual(renamed.json()["name"], "Cell Biology")
            self.assertEqual([item["notebook_id"] for item in listed.json()], [notebook_id])
            self.assertEqual(deleted.status_code, 204)
            self.assertEqual(after_delete.json(), [])
            vector_store_factory.return_value.__enter__.return_value.delete_notebook.assert_called_once()

    async def test_rejects_blank_notebook_name(self):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/notebooks",
                json={"name": "   "},
            )

        self.assertEqual(response.status_code, 422)

    async def test_lists_and_deletes_notebook_source(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            settings = Settings(
                sqlite_path=Path(temp_dir) / "notebooks.db",
                upload_dir=Path(temp_dir) / "uploads",
                chroma_dir=Path(temp_dir) / "chroma",
            )
            source_id = uuid4()
            with (
                patch("app.api.routes.get_settings", return_value=settings),
                patch("app.database.notebooks.get_settings", return_value=settings),
                patch("app.api.routes.VectorStore") as vector_store_factory,
            ):
                vector_store = vector_store_factory.return_value.__enter__.return_value
                vector_store.list_documents.return_value = [
                    StoredDocument(
                        document_id=str(source_id),
                        filename="lecture.pdf",
                        page_count=6,
                        chunk_count=14,
                    )
                ]
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                ) as client:
                    notebook_response = await client.post(
                        "/api/notebooks",
                        json={"name": "Source Test"},
                    )
                    notebook_id = notebook_response.json()["notebook_id"]
                    source_path = (
                        Path(temp_dir)
                        / "uploads"
                        / notebook_id
                        / f"{source_id}.pdf"
                    )
                    source_path.parent.mkdir(parents=True)
                    source_path.write_bytes(b"pdf placeholder")
                    sources = await client.get(
                        f"/api/notebooks/{notebook_id}/documents"
                    )
                    removed = await client.delete(
                        f"/api/notebooks/{notebook_id}/documents/{source_id}"
                    )

            self.assertEqual(sources.status_code, 200)
            self.assertEqual(sources.json()[0]["filename"], "lecture.pdf")
            self.assertEqual(sources.json()[0]["page_count"], 6)
            self.assertEqual(removed.status_code, 204)
            self.assertFalse(source_path.exists())
            vector_store.delete_document.assert_called_once()


if __name__ == "__main__":
    unittest.main()
