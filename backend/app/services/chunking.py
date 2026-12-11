from dataclasses import dataclass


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
