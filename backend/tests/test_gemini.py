import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from app.services.gemini import GeminiService, GeminiServiceError


class GeminiServiceTests(unittest.TestCase):
    @patch("app.services.gemini.get_settings")
    @patch("app.services.gemini.genai.Client")
    def test_generate_text_uses_configured_model(self, client_factory, settings):
        settings.return_value = SimpleNamespace(
            gemini_api_key="test-key",
            gemini_generation_model="test-generation-model",
            gemini_embedding_model="test-embedding-model",
        )
        client = client_factory.return_value
        client.models.generate_content.return_value = SimpleNamespace(
            text="A grounded response"
        )

        result = GeminiService().generate_text("A test prompt")

        self.assertEqual(result, "A grounded response")
        client.models.generate_content.assert_called_once_with(
            model="test-generation-model",
            contents="A test prompt",
        )

    @patch("app.services.gemini.get_settings")
    @patch("app.services.gemini.genai.Client")
    def test_generate_text_passes_system_instruction(
        self,
        client_factory,
        settings,
    ):
        settings.return_value = SimpleNamespace(
            gemini_api_key="test-key",
            gemini_generation_model="test-generation-model",
            gemini_embedding_model="test-embedding-model",
        )
        client = client_factory.return_value
        client.models.generate_content.return_value = SimpleNamespace(
            text="Grounded response"
        )

        result = GeminiService().generate_text(
            "Context and question",
            system_instruction="Use source context only.",
        )

        self.assertEqual(result, "Grounded response")
        call = client.models.generate_content.call_args
        self.assertEqual(
            call.kwargs["config"].system_instruction,
            "Use source context only.",
        )

    @patch("app.services.gemini.get_settings")
    @patch("app.services.gemini.genai.Client")
    def test_embed_text_uses_configured_model(self, client_factory, settings):
        settings.return_value = SimpleNamespace(
            gemini_api_key="test-key",
            gemini_generation_model="test-generation-model",
            gemini_embedding_model="test-embedding-model",
        )
        client = client_factory.return_value
        client.models.embed_content.return_value = SimpleNamespace(
            embeddings=[SimpleNamespace(values=[0.1, 0.2])]
        )

        result = GeminiService().embed_text("Course text")

        self.assertEqual(result, [0.1, 0.2])
        call = client.models.embed_content.call_args
        self.assertEqual(call.kwargs["model"], "test-embedding-model")
        self.assertEqual(call.kwargs["contents"], ["Course text"])
        self.assertEqual(call.kwargs["config"].task_type, "RETRIEVAL_QUERY")

    @patch("app.services.gemini.get_settings")
    @patch("app.services.gemini.genai.Client")
    def test_embed_documents_batches_with_retrieval_document_task(
        self,
        client_factory,
        settings,
    ):
        settings.return_value = SimpleNamespace(
            gemini_api_key="test-key",
            gemini_generation_model="test-generation-model",
            gemini_embedding_model="test-embedding-model",
        )
        client = client_factory.return_value
        client.models.embed_content.return_value = SimpleNamespace(
            embeddings=[
                SimpleNamespace(values=[0.1, 0.2]),
                SimpleNamespace(values=[0.3, 0.4]),
            ]
        )

        result = GeminiService().embed_documents(["First chunk", "Second chunk"])

        self.assertEqual(result, [[0.1, 0.2], [0.3, 0.4]])
        call = client.models.embed_content.call_args
        self.assertEqual(
            call.kwargs["contents"],
            ["First chunk", "Second chunk"],
        )
        self.assertEqual(call.kwargs["config"].task_type, "RETRIEVAL_DOCUMENT")

    @patch("app.services.gemini.get_settings")
    @patch("app.services.gemini.genai.Client")
    def test_embedding_transport_error_is_reported(self, client_factory, settings):
        settings.return_value = SimpleNamespace(
            gemini_api_key="test-key",
            gemini_generation_model="test-generation-model",
            gemini_embedding_model="test-embedding-model",
        )
        client_factory.return_value.models.embed_content.side_effect = (
            httpx.ConnectError("DNS lookup failed")
        )

        with self.assertRaises(GeminiServiceError) as raised:
            GeminiService().embed_query("Course text")

        self.assertIn("Unable to reach Gemini", str(raised.exception))
        self.assertIsNone(raised.exception.status_code)


if __name__ == "__main__":
    unittest.main()
