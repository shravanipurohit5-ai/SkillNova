"""Document Q&A (RAG) routes — thin handlers over ``app.rag.service``.

Pipeline: upload PDF/TXT → extract → chunk → embed with the installed
local ``nomic-embed-text`` → FAISS search → grounded answer from the
configured local Ollama LLM (``llama3.2``). Everything stays on this
machine; no paid API is used.
"""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.config import Settings, get_settings
from app.rag import service as rag_service_module
from app.rag.exceptions import (
    DocumentTooLargeError,
    InvalidDocumentError,
    NoDocumentsError,
    RagUnavailableError,
    UnsupportedFileError,
)
from app.schemas.rag import (
    DocumentUploadResponse,
    RagAskRequest,
    RagAskResponse,
    RagStatusResponse,
)

router = APIRouter(prefix="/rag", tags=["RAG Documents"])


def _map_rag_error(exc: Exception) -> HTTPException:
    if isinstance(exc, UnsupportedFileError):
        code = 415
    elif isinstance(exc, DocumentTooLargeError):
        code = 413
    elif isinstance(exc, InvalidDocumentError):
        code = 400
    elif isinstance(exc, NoDocumentsError):
        code = 400
    elif isinstance(exc, RagUnavailableError):
        code = 503
    else:  # pragma: no cover
        code = 500
    return HTTPException(status_code=code, detail=str(exc))


@router.get("/status", response_model=RagStatusResponse)
def rag_status() -> dict:
    try:
        return rag_service_module.get_rag_service().status()
    except RagUnavailableError as exc:
        raise _map_rag_error(exc) from exc


@router.post(
    "/documents", response_model=DocumentUploadResponse, status_code=201
)
def upload_document(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> dict:
    # Read at most limit+1 bytes synchronously (sync endpoint runs in a
    # threadpool, so blocking here is safe) and let the service validate.
    data = file.file.read(settings.rag_max_upload_bytes + 1)
    try:
        return rag_service_module.get_rag_service().ingest(
            filename=file.filename or "", data=data
        )
    except (
        UnsupportedFileError,
        DocumentTooLargeError,
        InvalidDocumentError,
        RagUnavailableError,
    ) as exc:
        raise _map_rag_error(exc) from exc
    finally:
        file.file.close()


@router.get("/documents")
def list_documents() -> list[dict]:
    return rag_service_module.get_rag_service().list_documents()


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str) -> None:
    if not rag_service_module.get_rag_service().delete_document(document_id):
        raise HTTPException(status_code=404, detail="Document not found.")


@router.post("/ask", response_model=RagAskResponse)
def ask_question(request: RagAskRequest) -> dict:
    try:
        return rag_service_module.get_rag_service().ask(
            question=request.question,
            language=request.language,
            top_k=request.top_k,
            model=request.model,
        )
    except (NoDocumentsError, RagUnavailableError) as exc:
        raise _map_rag_error(exc) from exc
