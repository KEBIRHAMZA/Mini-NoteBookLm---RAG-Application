import unittest
from uuid import uuid4

import chromadb

from app.database.vector_store import VectorStore
from app.services.chunking import DocumentChunk


class VectorStoreTests(unittest.TestCase):
    def test_search_is_scoped_to_notebook_and_returns_source_metadata(self):
        with VectorStore(client=chromadb.EphemeralClient()) as store:
            first_notebook = uuid4()
            second_notebook = uuid4()
            first_document = uuid4()
            second_document = uuid4()

            store.add_chunks(
                notebook_id=first_notebook,
                document_id=first_document,
                filename="biology.pdf",
                chunks=[DocumentChunk("Cell structure", 4, 0)],
                embeddings=[[1.0, 0.0]],
            )
            store.add_chunks(
                notebook_id=second_notebook,
                document_id=second_document,
                filename="chemistry.pdf",
                chunks=[DocumentChunk("Atomic structure", 2, 0)],
                embeddings=[[0.99, 0.01]],
            )

            results = store.search(
                query_embedding=[1.0, 0.0],
                notebook_id=first_notebook,
            )

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].text, "Cell structure")
            self.assertEqual(results[0].filename, "biology.pdf")
            self.assertEqual(results[0].page_number, 4)


if __name__ == "__main__":
    unittest.main()
