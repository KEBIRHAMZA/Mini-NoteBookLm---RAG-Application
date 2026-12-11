import pymupdf

from app.services.chunking import DocumentChunk, chunk_pages


class PDFProcessingError(Exception):
    pass


def extract_and_chunk_pdf(
    pdf_bytes: bytes,
    chunk_size: int,
    chunk_overlap: int,
) -> tuple[int, list[DocumentChunk]]:
    if not pdf_bytes:
        raise PDFProcessingError("The uploaded PDF is empty.")

    try:
        document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except pymupdf.FileDataError as error:
        raise PDFProcessingError("The uploaded file is not a readable PDF.") from error

    with document:
        if document.needs_pass:
            raise PDFProcessingError("Password-protected PDFs are not supported.")

        pages = [
            (page_number, page.get_text())
            for page_number, page in enumerate(document, start=1)
        ]
        chunks = chunk_pages(pages, chunk_size, chunk_overlap)
        if not chunks:
            raise PDFProcessingError(
                "No selectable text was found in the PDF. Scanned PDFs require OCR."
            )
        return document.page_count, chunks
