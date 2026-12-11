import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import patch

from app.database.vector_store import VectorSearchResult
from app.rag.answering import (
    INSUFFICIENT_EVIDENCE_ANSWER,
    INSUFFICIENT_EVIDENCE_ANSWER_FR,
    RAGAnswerService,
    build_context,
    detect_question_language,
)
from app.schemas.chat import ChatTurn, Citation


class FakeVectorStore:
    def __init__(self, results):
        self.results = results
        self.search_arguments = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return None

    def search(self, **kwargs):
        self.search_arguments = kwargs
        return self.results


class FakeGemini:
    def __init__(self, response="A source-supported answer [S1]."):
        self.response = response
        self.embedded_query = None
        self.generated_prompt = None
        self.system_instruction = None
        self.generate_calls = 0

    def embed_query(self, question):
        self.embedded_query = question
        return [0.1, 0.2]

    def generate_text(self, prompt, system_instruction=None):
        self.generate_calls += 1
        self.generated_prompt = prompt
        self.system_instruction = system_instruction
        return self.response


class RAGAnsweringTests(unittest.TestCase):
    def setUp(self):
        self.document_id = str(uuid4())
        self.notebook_id = uuid4()
        self.result = VectorSearchResult(
            text="Course material about cellular respiration.",
            document_id=self.document_id,
            filename="biology.pdf",
            page_number=8,
            distance=0.1,
        )

    @patch("app.rag.answering.get_settings")
    def test_returns_only_retrieved_citations_and_limits_retrieval(self, settings):
        settings.return_value = SimpleNamespace(
            retrieval_top_k=4,
            retrieval_candidate_k=12,
            max_context_chars=500,
        )
        vector_store = FakeVectorStore([self.result])
        gemini = FakeGemini("The process releases energy [S1]. See [S99].")

        service = RAGAnswerService(
            gemini=gemini,
            vector_store_factory=lambda: vector_store,
        )
        answer = service.answer(self.notebook_id, "What is cellular respiration?")

        self.assertIn("[S1]", answer.answer)
        self.assertNotIn("[S99]", answer.answer)
        self.assertEqual(len(answer.citations), 1)
        self.assertEqual(answer.citations[0].filename, "biology.pdf")
        self.assertEqual(answer.citations[0].page_number, 8)
        self.assertEqual(vector_store.search_arguments["top_k"], 12)
        self.assertIn("Source excerpts", gemini.generated_prompt)
        self.assertIn("Answer in English.", gemini.generated_prompt)
        self.assertIn("Do not use outside knowledge", gemini.system_instruction)
        normalized_instruction = " ".join(gemini.system_instruction.split())
        self.assertIn("same language as the student's question", normalized_instruction)
        self.assertIn(
            "translate technical terms idiomatically",
            normalized_instruction.lower(),
        )
        self.assertIn("Resolve ambiguous or translated terms", gemini.system_instruction)
        self.assertIn("broaden beyond the evidence", gemini.system_instruction)
        self.assertIn("concise but complete answer", gemini.system_instruction)
        self.assertIn("same excerpt", normalized_instruction)

    def test_detects_english_and_french_questions(self):
        self.assertEqual(detect_question_language("What are tokens?"), "English")
        self.assertEqual(
            detect_question_language("Donner la définition de Big Data"),
            "French",
        )
        self.assertIsNone(detect_question_language("Big Data?"))

    @patch("app.rag.answering.get_settings")
    def test_follow_up_uses_recent_cited_turn_for_retrieval_and_prompt(self, settings):
        settings.return_value = SimpleNamespace(
            retrieval_top_k=4,
            retrieval_candidate_k=12,
            max_context_chars=500,
        )
        turn = ChatTurn(
            turn_id=uuid4(),
            question="What is cellular respiration?",
            answer="It is a process that releases energy [S1].",
            citations=[
                Citation(
                    source_id="S1",
                    document_id=self.document_id,
                    filename="biology.pdf",
                    page_number=8,
                )
            ],
            created_at=datetime.now(timezone.utc),
        )
        gemini = FakeGemini()
        service = RAGAnswerService(
            gemini=gemini,
            vector_store_factory=lambda: FakeVectorStore([self.result]),
        )

        answer = service.answer(
            self.notebook_id,
            "Explain that again",
            history=[turn],
        )

        self.assertIn("cellular respiration", gemini.embedded_query.lower())
        self.assertIn("Recent conversation", gemini.generated_prompt)
        self.assertIn("reference resolution only; not evidence", gemini.generated_prompt)
        self.assertIn("What is cellular respiration?", gemini.generated_prompt)
        self.assertEqual(len(answer.citations), 1)

    @patch("app.rag.answering.get_settings")
    def test_follow_up_without_history_does_not_query_or_generate(self, settings):
        settings.return_value = SimpleNamespace(
            retrieval_top_k=4,
            retrieval_candidate_k=12,
            max_context_chars=500,
        )
        gemini = FakeGemini()
        service = RAGAnswerService(
            gemini=gemini,
            vector_store_factory=lambda: FakeVectorStore([self.result]),
        )

        answer = service.answer(self.notebook_id, "Explain that again")

        self.assertEqual(answer.answer, INSUFFICIENT_EVIDENCE_ANSWER)
        self.assertEqual(answer.citations, [])
        self.assertIsNone(gemini.embedded_query)
        self.assertEqual(gemini.generate_calls, 0)

    @patch("app.rag.answering.get_settings")
    def test_returns_not_found_without_generating_when_no_chunks_match(self, settings):
        settings.return_value = SimpleNamespace(
            retrieval_top_k=4,
            retrieval_candidate_k=12,
            max_context_chars=500,
        )
        gemini = FakeGemini()
        service = RAGAnswerService(
            gemini=gemini,
            vector_store_factory=lambda: FakeVectorStore([]),
        )

        answer = service.answer(self.notebook_id, "Question")

        self.assertEqual(answer.answer, INSUFFICIENT_EVIDENCE_ANSWER)
        self.assertEqual(answer.citations, [])
        self.assertEqual(gemini.generate_calls, 0)

    @patch("app.rag.answering.get_settings")
    def test_uses_french_fallback_for_unsupported_french_question(self, settings):
        settings.return_value = SimpleNamespace(
            retrieval_top_k=4,
            retrieval_candidate_k=12,
            max_context_chars=500,
        )
        gemini = FakeGemini("INSUFFICIENT_EVIDENCE")
        service = RAGAnswerService(
            gemini=gemini,
            vector_store_factory=lambda: FakeVectorStore([self.result]),
        )

        answer = service.answer(self.notebook_id, "Donner le résumé de React")

        self.assertEqual(answer.answer, INSUFFICIENT_EVIDENCE_ANSWER_FR)
        self.assertEqual(answer.citations, [])

    @patch("app.rag.answering.get_settings")
    def test_rejects_answer_with_no_valid_citation(self, settings):
        settings.return_value = SimpleNamespace(
            retrieval_top_k=4,
            retrieval_candidate_k=12,
            max_context_chars=500,
        )
        gemini = FakeGemini("Unsupported answer [S50].")
        service = RAGAnswerService(
            gemini=gemini,
            vector_store_factory=lambda: FakeVectorStore([self.result]),
        )

        answer = service.answer(self.notebook_id, "Question")

        self.assertEqual(answer.answer, INSUFFICIENT_EVIDENCE_ANSWER)
        self.assertEqual(answer.citations, [])

    def test_context_never_exceeds_character_budget(self):
        long_result = VectorSearchResult(
            text="x" * 1000,
            document_id=self.document_id,
            filename="biology.pdf",
            page_number=1,
            distance=0.1,
        )

        context, source_map = build_context([long_result], max_context_chars=80)

        self.assertLessEqual(len(context), 80)
        self.assertEqual(list(source_map), ["S1"])


if __name__ == "__main__":
    unittest.main()
