import shutil
from uuid import UUID, uuid4

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status

from app.core.config import get_settings
from app.database.chat_history import ChatHistoryError, ChatHistoryStore
from app.database.notebooks import NotebookStore, NotebookStoreError
from app.database.vector_store import VectorStore, VectorStoreError
from app.rag.answering import RAGAnswerService
from app.schemas.chat import ChatRequest, ChatTurn
from app.schemas.documents import DocumentUploadResponse
from app.schemas.notebooks import DocumentSource, Notebook, NotebookInput
from app.services.gemini import GeminiService, GeminiServiceError
from app.services.pdf_processing import PDFProcessingError, extract_and_chunk_pdf

router = APIRouter()


def gemini_error_status(error: GeminiServiceError) -> int:
    if error.status_code is not None and 400 <= error.status_code <= 599:
        return error.status_code
    return status.HTTP_503_SERVICE_UNAVAILABLE


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/notebooks", response_model=list[Notebook])
def list_notebooks() -> list[Notebook]:
    try:
        return NotebookStore().list()
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error


@router.post(
    "/notebooks",
    response_model=Notebook,
    status_code=status.HTTP_201_CREATED,
)
def create_notebook(request: NotebookInput) -> Notebook:
    try:
        return NotebookStore().create(request.name)
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error


@router.patch("/notebooks/{notebook_id}", response_model=Notebook)
def rename_notebook(notebook_id: UUID, request: NotebookInput) -> Notebook:
    try:
        notebook = NotebookStore().rename(notebook_id, request.name)
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    if notebook is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found.")
    return notebook


@router.delete(
    "/notebooks/{notebook_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_notebook(notebook_id: UUID) -> None:
    try:
        notebook = NotebookStore().get(notebook_id)
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    if notebook is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found.")

    settings = get_settings()
    try:
        with VectorStore() as vector_store:
            vector_store.delete_notebook(notebook_id)
    except VectorStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error

    upload_directory = settings.upload_dir / str(notebook_id)
    if upload_directory.exists():
        try:
            shutil.rmtree(upload_directory)
        except OSError as error:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to remove notebook PDF files.",
            ) from error

    try:
        ChatHistoryStore().delete_notebook(notebook_id)
        if not NotebookStore().delete(notebook_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notebook not found.",
            )
    except ChatHistoryError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error


@router.get(
    "/notebooks/{notebook_id}/documents",
    response_model=list[DocumentSource],
)
def list_documents(notebook_id: UUID) -> list[DocumentSource]:
    try:
        notebook = NotebookStore().get(notebook_id)
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    if notebook is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found.")

    try:
        with VectorStore() as vector_store:
            documents = vector_store.list_documents(notebook_id)
    except VectorStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error
    return [
        DocumentSource(
            document_id=UUID(document.document_id),
            filename=document.filename,
            page_count=document.page_count,
            chunk_count=document.chunk_count,
        )
        for document in documents
    ]


@router.post(
    "/notebooks/{notebook_id}/documents",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    notebook_id: UUID,
    file: UploadFile = File(...),
) -> DocumentUploadResponse:
    settings = get_settings()
    try:
        notebook = NotebookStore().get(notebook_id)
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    if notebook is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found.")

    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF files are supported.",
        )

    pdf_bytes = file.file.read(settings.max_upload_bytes + 1)
    if len(pdf_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="The PDF exceeds the configured upload size limit.",
        )

    try:
        page_count, chunks = extract_and_chunk_pdf(
            pdf_bytes,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            use_langchain_chunking=settings.use_langchain_chunking,
        )
    except PDFProcessingError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

    document_id = uuid4()
    document_path = (
        settings.upload_dir / str(notebook_id) / f"{document_id}.pdf"
    )
    try:
        embeddings = GeminiService().embed_documents(
            [chunk.text for chunk in chunks]
        )
    except GeminiServiceError as error:
        raise HTTPException(
            status_code=gemini_error_status(error),
            detail=str(error),
        ) from error

    try:
        with VectorStore() as vector_store:
            vector_store.add_chunks(
                notebook_id=notebook_id,
                document_id=document_id,
                filename=filename,
                chunks=chunks,
                embeddings=embeddings,
                page_count=page_count,
            )
            try:
                document_path.parent.mkdir(parents=True, exist_ok=True)
                document_path.write_bytes(pdf_bytes)
            except OSError as error:
                vector_store.delete_document(document_id)
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to store the uploaded PDF.",
                ) from error
    except VectorStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error

    return DocumentUploadResponse(
        document_id=document_id,
        notebook_id=notebook_id,
        filename=filename,
        page_count=page_count,
        chunk_count=len(chunks),
    )


@router.delete(
    "/notebooks/{notebook_id}/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_document(notebook_id: UUID, document_id: UUID) -> None:
    try:
        notebook = NotebookStore().get(notebook_id)
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    if notebook is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found.")

    try:
        with VectorStore() as vector_store:
            documents = vector_store.list_documents(notebook_id)
            if not any(item.document_id == str(document_id) for item in documents):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Document not found in this notebook.",
                )
            document_path = (
                get_settings().upload_dir
                / str(notebook_id)
                / f"{document_id}.pdf"
            )
            try:
                document_path.unlink(missing_ok=True)
            except OSError as error:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to remove the uploaded PDF.",
                ) from error
            vector_store.delete_document(document_id)
    except VectorStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error


@router.post(
    "/notebooks/{notebook_id}/chat",
    response_model=ChatTurn,
    status_code=status.HTTP_201_CREATED,
)
def ask_question(notebook_id: UUID, request: ChatRequest) -> ChatTurn:
    try:
        notebook = NotebookStore().get(notebook_id)
    except NotebookStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
    if notebook is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notebook not found.")

    try:
        history_store = ChatHistoryStore()
        recent_turns = history_store.list_turns(notebook_id, limit=2)
    except ChatHistoryError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error

    try:
        result = RAGAnswerService().answer(
            notebook_id,
            request.question,
            history=recent_turns,
        )
    except GeminiServiceError as error:
        raise HTTPException(
            status_code=gemini_error_status(error),
            detail=str(error),
        ) from error
    except VectorStoreError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        ) from error

    try:
        return history_store.add_turn(
            notebook_id=notebook_id,
            question=request.question,
            answer=result.answer,
            citations=result.citations,
        )
    except ChatHistoryError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error


@router.get(
    "/notebooks/{notebook_id}/chat/history",
    response_model=list[ChatTurn],
)
def get_chat_history(
    notebook_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[ChatTurn]:
    try:
        return ChatHistoryStore().list_turns(notebook_id, limit)
    except ChatHistoryError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error),
        ) from error
