import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx

from app.core.config import Settings
from app.main import app
from app.rag.answering import AnswerResult


class ChatApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_posted_turn_is_available_in_notebook_history(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            settings = Settings(sqlite_path=Path(temp_dir) / "chat.db")
            notebook_id = uuid4()

            with (
                patch("app.api.routes.RAGAnswerService") as rag_factory,
                patch("app.api.routes.NotebookStore") as notebook_factory,
                patch("app.database.chat_history.get_settings", return_value=settings),
            ):
                notebook_factory.return_value.get.return_value = object()
                rag_factory.return_value.answer.side_effect = [
                    AnswerResult(
                        answer="A source-backed answer [S1].",
                        citations=[],
                    ),
                    AnswerResult(
                        answer="A follow-up answer [S1].",
                        citations=[],
                    ),
                ]
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://test",
                ) as client:
                    created = await client.post(
                        f"/api/notebooks/{notebook_id}/chat",
                        json={"question": "  What is covered?  "},
                    )
                    follow_up = await client.post(
                        f"/api/notebooks/{notebook_id}/chat",
                        json={"question": "Explain that again"},
                    )
                    history = await client.get(
                        f"/api/notebooks/{notebook_id}/chat/history"
                    )
                    other_history = await client.get(
                        f"/api/notebooks/{uuid4()}/chat/history"
                    )

            self.assertEqual(created.status_code, 201)
            self.assertEqual(created.json()["question"], "What is covered?")
            self.assertEqual(follow_up.status_code, 201)
            self.assertEqual(len(history.json()), 2)
            self.assertEqual(history.json()[0]["answer"], "A source-backed answer [S1].")
            follow_up_history = (
                rag_factory.return_value.answer.call_args_list[1].kwargs["history"]
            )
            self.assertEqual(follow_up_history[0].question, "What is covered?")
            self.assertEqual(other_history.json(), [])


if __name__ == "__main__":
    unittest.main()
