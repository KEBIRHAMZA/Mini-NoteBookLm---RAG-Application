from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from uuid import UUID

import chromadb

from app.core.config import get_settings
from app.services.chunking import DocumentChunk

COLLECTION_NAME = "course_chunks"


class VectorStoreError(Exception):
    pass


@dataclass(frozen=True)
class VectorSearchResult:
    text: str
    document_id: str
    filename: str
    page_number: int
    distance: float


@dataclass(frozen=True)
class StoredDocument:
    document_id: str
    filename: str
    page_count: int
    chunk_count: int


class VectorStore:
    def __init__(
        self,
        persist_directory: Path | None = None,
        client: chromadb.ClientAPI | None = None,
    ) -> None:
        settings = get_settings()
        directory = persist_directory or settings.chroma_dir
        try:
            self._client = (
                client
                if client is not None
                else chromadb.PersistentClient(path=str(directory))
            )
            self._collection = self._client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
        except chromadb.errors.ChromaError as error:
            raise VectorStoreError("Unable to initialize ChromaDB.") from error

    def __enter__(self) -> "VectorStore":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._client.close()

    def add_chunks(
        self,
        notebook_id: UUID,
        document_id: UUID,
        filename: str,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
        page_count: int | None = None,
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Each document chunk must have one embedding.")
        if not chunks:
            return

        try:
            self._collection.upsert(
                ids=[f"{document_id}:{chunk.chunk_index}" for chunk in chunks],
                documents=[chunk.text for chunk in chunks],
                embeddings=embeddings,
                metadatas=[
                    {
                        "notebook_id": str(notebook_id),
                        "document_id": str(document_id),
                        "filename": filename,
                        "page_number": chunk.page_number,
                        "page_count": page_count or max(
                            item.page_number for item in chunks
                        ),
                        "chunk_index": chunk.chunk_index,
                    }
                    for chunk in chunks
                ],
            )
        except chromadb.errors.ChromaError as error:
            raise VectorStoreError("Failed to save document embeddings.") from error

    def search(
        self,
        query_embedding: list[float],
        notebook_id: UUID,
        top_k: int = 4,
    ) -> list[VectorSearchResult]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        try:
            matches = self._collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where={"notebook_id": str(notebook_id)},
                include=["documents", "metadatas", "distances"],
            )
        except chromadb.errors.ChromaError as error:
            raise VectorStoreError("Failed to search document embeddings.") from error
        documents = matches["documents"][0]
        metadatas = matches["metadatas"][0]
        distances = matches["distances"][0]
        return [
            VectorSearchResult(
                text=text,
                document_id=metadata["document_id"],
                filename=metadata["filename"],
                page_number=metadata["page_number"],
                distance=distance,
            )
            for text, metadata, distance in zip(documents, metadatas, distances)
        ]

    def delete_document(self, document_id: UUID) -> None:
        try:
            self._collection.delete(where={"document_id": str(document_id)})
        except chromadb.errors.ChromaError as error:
            raise VectorStoreError("Failed to remove document embeddings.") from error

    def list_documents(self, notebook_id: UUID) -> list[StoredDocument]:
        try:
            result = self._collection.get(
                where={"notebook_id": str(notebook_id)},
                include=["metadatas"],
            )
        except chromadb.errors.ChromaError as error:
            raise VectorStoreError("Failed to list notebook documents.") from error

        documents: dict[str, dict[str, str | int]] = {}
        for metadata in result["metadatas"] or []:
            document_id = metadata["document_id"]
            document = documents.setdefault(
                document_id,
                {
                    "filename": metadata["filename"],
                    "page_count": metadata["page_count"],
                    "chunk_count": 0,
                },
            )
            document["chunk_count"] = int(document["chunk_count"]) + 1

        return [
            StoredDocument(
                document_id=document_id,
                filename=str(document["filename"]),
                page_count=int(document["page_count"]),
                chunk_count=int(document["chunk_count"]),
            )
            for document_id, document in documents.items()
        ]

    def delete_notebook(self, notebook_id: UUID) -> None:
        try:
            self._collection.delete(where={"notebook_id": str(notebook_id)})
        except chromadb.errors.ChromaError as error:
            raise VectorStoreError("Failed to remove notebook embeddings.") from error
