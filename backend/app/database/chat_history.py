import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.schemas.chat import ChatTurn, Citation


class ChatHistoryError(Exception):
    pass


class ChatHistoryStore:
    def __init__(self, database_path: Path | None = None) -> None:
        settings = get_settings()
        self._database_path = database_path or settings.sqlite_path
        try:
            self._database_path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self._database_path)) as connection:
                with connection:
                    connection.execute(
                        """
                        CREATE TABLE IF NOT EXISTS chat_turns (
                            turn_id TEXT PRIMARY KEY,
                            notebook_id TEXT NOT NULL,
                            question TEXT NOT NULL,
                            answer TEXT NOT NULL,
                            citations_json TEXT NOT NULL,
                            created_at TEXT NOT NULL
                        )
                        """
                    )
                    connection.execute(
                        """
                        CREATE INDEX IF NOT EXISTS ix_chat_turns_notebook_created
                        ON chat_turns (notebook_id, created_at)
                        """
                    )
        except (OSError, sqlite3.Error) as error:
            raise ChatHistoryError("Unable to initialize chat history storage.") from error

    def add_turn(
        self,
        notebook_id: UUID,
        question: str,
        answer: str,
        citations: list[Citation],
    ) -> ChatTurn:
        turn = ChatTurn(
            turn_id=uuid4(),
            question=question,
            answer=answer,
            citations=citations,
            created_at=datetime.now(timezone.utc),
        )
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                with connection:
                    connection.execute(
                        """
                        INSERT INTO chat_turns (
                            turn_id, notebook_id, question, answer,
                            citations_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(turn.turn_id),
                            str(notebook_id),
                            question,
                            answer,
                            json.dumps(
                                [
                                    citation.model_dump(mode="json")
                                    for citation in citations
                                ]
                            ),
                            turn.created_at.isoformat(),
                        ),
                    )
        except (OSError, sqlite3.Error) as error:
            raise ChatHistoryError("Unable to save chat history.") from error
        return turn

    def list_turns(self, notebook_id: UUID, limit: int = 100) -> list[ChatTurn]:
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                rows = connection.execute(
                    """
                    SELECT turn_id, question, answer, citations_json, created_at
                    FROM chat_turns
                    WHERE notebook_id = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (str(notebook_id), limit),
                ).fetchall()
        except (OSError, sqlite3.Error) as error:
            raise ChatHistoryError("Unable to read chat history.") from error

        return [
            ChatTurn(
                turn_id=UUID(turn_id),
                question=question,
                answer=answer,
                citations=[Citation.model_validate(item) for item in json.loads(citations)],
                created_at=datetime.fromisoformat(created_at),
            )
            for turn_id, question, answer, citations, created_at in reversed(rows)
        ]

    def delete_notebook(self, notebook_id: UUID) -> None:
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                with connection:
                    connection.execute(
                        "DELETE FROM chat_turns WHERE notebook_id = ?",
                        (str(notebook_id),),
                    )
        except (OSError, sqlite3.Error) as error:
            raise ChatHistoryError("Unable to delete notebook chat history.") from error
