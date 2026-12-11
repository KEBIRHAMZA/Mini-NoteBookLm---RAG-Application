import unittest

from app.services.chunking import chunk_pages, chunk_pages_with_langchain


class ChunkingTests(unittest.TestCase):
    def test_chunks_overlap_and_keep_source_page(self):
        chunks = chunk_pages([(3, "abcdefghij")], chunk_size=6, chunk_overlap=2)

        self.assertEqual(
            [(chunk.text, chunk.page_number) for chunk in chunks],
            [("abcdef", 3), ("efghij", 3)],
        )

    def test_rejects_overlap_equal_to_chunk_size(self):
        with self.assertRaises(ValueError):
            chunk_pages([(1, "text")], chunk_size=4, chunk_overlap=4)

    def test_langchain_chunks_overlap_and_keep_page_metadata(self):
        chunks = chunk_pages_with_langchain(
            [(3, "abcdefghij")],
            chunk_size=6,
            chunk_overlap=2,
        )

        self.assertEqual(
            [(chunk.text, chunk.page_number) for chunk in chunks],
            [("abcdef", 3), ("efghij", 3)],
        )


if __name__ == "__main__":
    unittest.main()
