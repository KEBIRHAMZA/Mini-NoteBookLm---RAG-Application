from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_text_splitters import CharacterTextSplitter


@dataclass(frozen=True)
class DocumentChunk:
    text: str
    page_number: int
    chunk_index: int


def chunk_pages(
    pages: list[tuple[int, str]],
    chunk_size: int,
    chunk_overlap: int,
) -> list[DocumentChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size.")

    chunks: list[DocumentChunk] = []
    step = chunk_size - chunk_overlap

    for page_number, page_text in pages:
        text = page_text.strip()
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        text=chunk_text,
                        page_number=page_number,
                        chunk_index=len(chunks),
                    )
                )
            if end == len(text):
                break
            start += step

    return chunks


def chunk_pages_with_langchain(
    pages: list[tuple[int, str]],
    chunk_size: int,
    chunk_overlap: int,
) -> list[DocumentChunk]:
    """Split page text with LangChain while preserving page metadata."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size.")

    splitter = CharacterTextSplitter(
        separator="",
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        keep_separator=False,
    )
    chunks: list[DocumentChunk] = []

    for page_number, page_text in pages:
        page_document = Document(
            page_content=page_text,
            metadata={"page_number": page_number},
        )
        for split_document in splitter.split_documents([page_document]):
            chunk_text = split_document.page_content.strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        text=chunk_text,
                        page_number=split_document.metadata["page_number"],
                        chunk_index=len(chunks),
                    )
                )

    return chunks
