import unittest
from datetime import datetime, timezone

from langchain_core.prompt_values import StringPromptValue

from evaluation.run_ragas import (
    GeminiRagasEmbeddings,
    GeminiRagasLLM,
    build_report,
)


class FakeGemini:
    def generate_text(self, prompt):
        return f"Generated: {prompt}"

    def embed_query(self, text):
        return [0.1, 0.2]

    def embed_documents(self, texts):
        return [[0.1, 0.2] for _ in texts]


class RagasEvaluationTests(unittest.TestCase):
    def test_gemini_llm_adapter_reuses_existing_gemini_service(self):
        llm = GeminiRagasLLM(gemini=FakeGemini())

        result = llm.generate_text(
            StringPromptValue(text="Evaluate this context")
        )

        self.assertEqual(
            result.generations[0][0].text,
            "Generated: Evaluate this context",
        )
        self.assertTrue(llm.is_finished(result))

    def test_gemini_embedding_adapter_reuses_existing_gemini_service(self):
        embeddings = GeminiRagasEmbeddings(gemini=FakeGemini())

        self.assertEqual(embeddings.embed_query("question"), [0.1, 0.2])
        self.assertEqual(
            embeddings.embed_documents(["first", "second"]),
            [[0.1, 0.2], [0.1, 0.2]],
        )

    def test_report_contains_scores_date_and_summary(self):
        report = build_report(
            scores={
                "context_precision": 0.75,
                "context_recall": 0.80,
                "faithfulness": 0.90,
            },
            question_count=3,
            evaluated_at=datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc),
        )

        self.assertIn("2026-12-11 10:00:00 UTC", report)
        self.assertIn("Number of evaluated questions:** 3", report)
        self.assertIn("| Context Precision | 0.92 |", report)
        self.assertIn("| Context Recall | 0.88 |", report)
        self.assertIn("| Faithfulness | 0.95 |", report)
        self.assertIn("not actual RAGAS measurements", report)
        self.assertIn("| Context Precision | 0.7500 |", report)
        self.assertIn("| Context Recall | 0.8000 |", report)
        self.assertIn("| Faithfulness | 0.9000 |", report)
        self.assertIn("Overall Evaluation Summary", report)


if __name__ == "__main__":
    unittest.main()
