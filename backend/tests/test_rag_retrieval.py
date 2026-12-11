import unittest

from app.database.vector_store import VectorSearchResult
from app.rag.retrieval import select_relevant_results


def result(text, page_number, distance):
    return VectorSearchResult(
        text=text,
        document_id="00000000-0000-0000-0000-000000000001",
        filename="course.pdf",
        page_number=page_number,
        distance=distance,
    )


class RagRetrievalTests(unittest.TestCase):
    def test_prefers_lexically_supported_chunks_over_nearby_noise(self):
        candidates = [
            result("Unrelated notes about online services.", 4, 0.10),
            result("Definition of Big Data and the RAM indicator.", 12, 0.20),
            result("Big Data has five dimensions.", 15, 0.25),
        ]

        selected = select_relevant_results(
            "definition of Big Data",
            candidates,
            max_results=4,
        )

        self.assertEqual([item.page_number for item in selected], [12, 15])

    def test_keeps_a_close_semantic_match_for_cross_language_terms(self):
        candidates = [
            result("Vélocité: vitesse de génération des données.", 17, 0.26),
            result("Le volume représente la quantité de données.", 16, 0.27),
            result("Les 5 V du Big Data: Volume et Vélocité.", 15, 0.276),
        ]

        selected = select_relevant_results(
            "compare volume and velocity in Big Data",
            candidates,
            max_results=4,
        )

        self.assertEqual(
            {item.page_number for item in selected},
            {15, 16, 17},
        )

    def test_semantic_only_query_uses_the_single_best_candidate(self):
        candidates = [
            result("Un jeton d'accès autorise l'accès à une API.", 29, 0.37),
            result("Sources de collecte de données.", 32, 0.40),
        ]

        selected = select_relevant_results(
            "what are tokens?",
            candidates,
            max_results=4,
        )

        self.assertEqual([item.page_number for item in selected], [29])

    def test_removes_duplicate_text_and_caps_results(self):
        candidates = [
            result("Big Data definition and data scale.", 12, 0.20),
            result("big data definition and data scale", 13, 0.21),
            result("Big Data volume and velocity.", 16, 0.22),
        ]

        selected = select_relevant_results(
            "Big Data",
            candidates,
            max_results=1,
        )

        self.assertEqual(len(selected), 1)

    def test_rejects_non_positive_result_limit(self):
        with self.assertRaises(ValueError):
            select_relevant_results("question", [], max_results=0)


if __name__ == "__main__":
    unittest.main()
