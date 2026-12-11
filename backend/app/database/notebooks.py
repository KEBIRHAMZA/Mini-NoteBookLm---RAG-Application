import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from app.core.config import get_settings
from app.schemas.notebooks import Notebook


class NotebookStoreError(Exception):
    pass


class NotebookStore:
    def __init__(self, database_path: Path | None = None) -> None:
        settings = get_settings()
        self._database_path = database_path or settings.sqlite_path
        try:
            self._database_path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self._database_path)) as connection:
                with connection:
                    connection.execute(
                        """
                        CREATE TABLE IF NOT EXISTS notebooks (
                            notebook_id TEXT PRIMARY KEY,
                            name TEXT NOT NULL,
                            created_at TEXT NOT NULL,
                            updated_at TEXT NOT NULL
                        )
                        """
                    )
        except (OSError, sqlite3.Error) as error:
            raise NotebookStoreError("Unable to initialize notebook storage.") from error

    def create(self, name: str) -> Notebook:
        now = datetime.now(timezone.utc)
        notebook = Notebook(
            notebook_id=uuid4(),
            name=name,
            created_at=now,
            updated_at=now,
        )
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                with connection:
                    connection.execute(
                        """
                        INSERT INTO notebooks (notebook_id, name, created_at, updated_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            str(notebook.notebook_id),
                            notebook.name,
                            notebook.created_at.isoformat(),
                            notebook.updated_at.isoformat(),
                        ),
                    )
        except (OSError, sqlite3.Error) as error:
            raise NotebookStoreError("Unable to create notebook.") from error
        return notebook

    def list(self) -> list[Notebook]:
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                rows = connection.execute(
                    """
                    SELECT notebook_id, name, created_at, updated_at
                    FROM notebooks
                    ORDER BY updated_at DESC
                    """
                ).fetchall()
        except (OSError, sqlite3.Error) as error:
            raise NotebookStoreError("Unable to list notebooks.") from error
        return [self._from_row(row) for row in rows]

    def get(self, notebook_id: UUID) -> Notebook | None:
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                row = connection.execute(
                    """
                    SELECT notebook_id, name, created_at, updated_at
                    FROM notebooks
                    WHERE notebook_id = ?
                    """,
                    (str(notebook_id),),
                ).fetchone()
        except (OSError, sqlite3.Error) as error:
            raise NotebookStoreError("Unable to read notebook.") from error
        return self._from_row(row) if row else None

    def rename(self, notebook_id: UUID, name: str) -> Notebook | None:
        now = datetime.now(timezone.utc).isoformat()
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                with connection:
                    cursor = connection.execute(
                        """
                        UPDATE notebooks
                        SET name = ?, updated_at = ?
                        WHERE notebook_id = ?
                        """,
                        (name, now, str(notebook_id)),
                    )
                    if cursor.rowcount == 0:
                        return None
        except (OSError, sqlite3.Error) as error:
            raise NotebookStoreError("Unable to rename notebook.") from error
        return self.get(notebook_id)

    def delete(self, notebook_id: UUID) -> bool:
        try:
            with closing(sqlite3.connect(self._database_path)) as connection:
                with connection:
                    cursor = connection.execute(
                        "DELETE FROM notebooks WHERE notebook_id = ?",
                        (str(notebook_id),),
                    )
        except (OSError, sqlite3.Error) as error:
            raise NotebookStoreError("Unable to delete notebook.") from error
        return cursor.rowcount > 0

    @staticmethod
    def _from_row(row: tuple[str, str, str, str]) -> Notebook:
        notebook_id, name, created_at, updated_at = row
        return Notebook(
            notebook_id=UUID(notebook_id),
            name=name,
            created_at=datetime.fromisoformat(created_at),
            updated_at=datetime.fromisoformat(updated_at),
        )
