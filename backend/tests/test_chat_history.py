import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from app.database.chat_history import ChatHistoryStore
from app.schemas.chat import Citation


class ChatHistoryTests(unittest.TestCase):
    def test_turns_are_persistent_and_scoped_to_their_notebook(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            store = ChatHistoryStore(Path(temp_dir) / "chat.db")
            first_notebook = uuid4()
            second_notebook = uuid4()
            citation = Citation(
                source_id="S1",
                document_id=uuid4(),
                filename="biology.pdf",
                page_number=5,
            )

            first_turn = store.add_turn(
                first_notebook,
                "Question one",
                "Answer one",
                [citation],
            )
            store.add_turn(second_notebook, "Other question", "Other answer", [])

            history = store.list_turns(first_notebook)

            self.assertEqual(len(history), 1)
            self.assertEqual(history[0].turn_id, first_turn.turn_id)
            self.assertEqual(history[0].citations[0], citation)
            self.assertEqual(store.list_turns(uuid4()), [])


if __name__ == "__main__":
    unittest.main()
