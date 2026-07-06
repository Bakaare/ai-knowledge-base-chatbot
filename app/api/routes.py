from typing import Any

from fastapi import Depends
from fastapi import File
from fastapi import APIRouter, Request
from fastapi import UploadFile
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import get_settings
from app.constants import APP_VERSION
from app.database import get_db
from app.services.dashboard import DashboardService
from app.services.documents import DocumentService
from app.services.documents import DocumentServiceError
from app.services.health import HealthService
from app.services.processing import ProcessingService
from app.schemas.document import DocumentListResponse
from app.schemas.document import DocumentResponse
from app.schemas.chat import ChatRequest
from app.schemas.chat import ConversationHistoryResponse
from app.schemas.search import SearchHistoryResponse
from app.schemas.search import SearchRequest
from app.utils.files import format_file_size
from app.utils.logging import logger
from app.utils.responses import error_response
from app.utils.responses import success_response
from app.models.conversation import Conversation
from app.models.search import SearchHistory
from app.services.rag import RAGService
from app.services.rag import RAGServiceError
from app.services.search import SearchService
from app.services.search import SearchServiceError
import json


router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
settings = get_settings()
health_service = HealthService(settings=settings, version=APP_VERSION)
templates.env.globals["app_name"] = settings.app_name
templates.env.globals["app_version"] = APP_VERSION
templates.env.globals["format_file_size"] = format_file_size


@router.get("/health", tags=["System"])
def health_check() -> dict[str, Any]:
    logger.info("Health check requested")
    health_status = health_service.get_status()
    return success_response(
        message="Application is healthy",
        data={
            "status": health_status.status,
            "app": health_status.app,
            "version": health_status.version,
        },
    )


@router.get("/", tags=["Pages"])
def dashboard(request: Request, db: Session = Depends(get_db)):
    dashboard_service = DashboardService(db=db, settings=settings)
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "page_title": "Dashboard",
            "active_page": "dashboard",
            "stats": dashboard_service.get_stats(),
        },
    )


@router.get("/upload", tags=["Pages"])
def upload(request: Request):
    return templates.TemplateResponse(
        "upload.html",
        {
            "request": request,
            "page_title": "Upload",
            "active_page": "upload",
        },
    )


@router.get("/documents", tags=["Pages"])
def documents(request: Request, db: Session = Depends(get_db)):
    document_service = DocumentService(db=db, settings=settings)
    return templates.TemplateResponse(
        "documents.html",
        {
            "request": request,
            "page_title": "Documents",
            "active_page": "documents",
            "documents": document_service.list_documents(),
        },
    )


@router.get("/chat", tags=["Pages"])
def chat(request: Request, db: Session = Depends(get_db)):
    recent_conversations = (
        db.query(Conversation)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        .limit(8)
        .all()
    )
    return templates.TemplateResponse(
        "chat.html",
        {
            "request": request,
            "page_title": "Chat",
            "active_page": "chat",
            "recent_conversations": recent_conversations,
        },
    )


@router.get("/history", tags=["Pages"])
def history(request: Request, db: Session = Depends(get_db)):
    conversations = RAGService(db=db, settings=settings).list_history()
    searches = SearchService(db=db, settings=settings).list_history()
    return templates.TemplateResponse(
        "history.html",
        {
            "request": request,
            "page_title": "History",
            "active_page": "history",
            "conversations": conversations,
            "searches": searches,
        },
    )


@router.post(
    "/api/documents/upload",
    tags=["Documents"],
    summary="Upload a PDF document",
    description="Validates and stores a PDF document, then persists document metadata.",
)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    document_service = DocumentService(db=db, settings=settings)
    try:
        document = await document_service.upload_document(file)
        document = ProcessingService(db=db, settings=settings).process_document(document.id)
    except DocumentServiceError as exc:
        return error_response(exc.message, exc.error, exc.status_code)

    return success_response(
        message="Document uploaded successfully.",
        data=DocumentResponse.model_validate(document).model_dump(mode="json"),
    )


@router.get(
    "/api/documents",
    tags=["Documents"],
    summary="List documents",
    description="Returns all uploaded document metadata ordered by newest upload first.",
)
def list_documents(db: Session = Depends(get_db)):
    document_service = DocumentService(db=db, settings=settings)
    documents = document_service.list_documents()
    response = DocumentListResponse(
        documents=[DocumentResponse.model_validate(document) for document in documents],
        total=len(documents),
    )
    return success_response(
        message="Documents retrieved successfully.",
        data=response.model_dump(mode="json"),
    )


@router.get(
    "/api/documents/{document_id}",
    tags=["Documents"],
    summary="Get a document",
    description="Returns metadata for a single uploaded document.",
)
def get_document(document_id: int, db: Session = Depends(get_db)):
    document_service = DocumentService(db=db, settings=settings)
    try:
        document = document_service.get_document(document_id)
    except DocumentServiceError as exc:
        return error_response(exc.message, exc.error, exc.status_code)

    return success_response(
        message="Document retrieved successfully.",
        data=DocumentResponse.model_validate(document).model_dump(mode="json"),
    )


@router.post(
    "/api/documents/{document_id}/reprocess",
    tags=["Documents"],
    summary="Reprocess a document",
    description="Reruns PDF extraction, chunking, embedding generation, and vector indexing.",
)
def reprocess_document(document_id: int, db: Session = Depends(get_db)):
    document_service = DocumentService(db=db, settings=settings)
    try:
        document_service.get_document(document_id)
    except DocumentServiceError as exc:
        return error_response(exc.message, exc.error, exc.status_code)

    document = ProcessingService(db=db, settings=settings).process_document(document_id)
    return success_response(
        message="Document reprocessing completed.",
        data=DocumentResponse.model_validate(document).model_dump(mode="json"),
    )


@router.delete(
    "/api/documents/{document_id}",
    tags=["Documents"],
    summary="Delete a document",
    description="Deletes document metadata and removes its stored PDF file.",
)
def delete_document(document_id: int, db: Session = Depends(get_db)):
    document_service = DocumentService(db=db, settings=settings)
    try:
        document_service.delete_document(document_id)
    except DocumentServiceError as exc:
        return error_response(exc.message, exc.error, exc.status_code)

    return success_response(
        message="Document deleted successfully.",
        data={"id": document_id},
    )


@router.post("/api/chat", tags=["Chat"], summary="Ask the knowledge base")
def chat_api(payload: ChatRequest, db: Session = Depends(get_db)):
    try:
        conversation, citations = RAGService(db=db, settings=settings).answer_question(
            question=payload.question,
            top_k=payload.top_k,
        )
    except RAGServiceError as exc:
        return error_response(exc.message, exc.error, exc.status_code)

    return success_response(
        message="Answer generated successfully.",
        data={
            "answer": conversation.answer,
            "conversation_id": conversation.id,
            "citations": [citation.__dict__ for citation in citations],
        },
    )


@router.get("/api/chat/history", tags=["Chat"], summary="List chat history")
def chat_history_api(db: Session = Depends(get_db)):
    conversations = RAGService(db=db, settings=settings).list_history()
    return success_response(
        message="Chat history retrieved successfully.",
        data=[
            ConversationHistoryResponse(
                id=item.id,
                question=item.question,
                answer=item.answer,
                citations=json.loads(item.citations_json),
                retrieved_chunks=item.retrieved_chunks,
                created_at=item.created_at,
                updated_at=item.updated_at,
            ).model_dump(mode="json")
            for item in conversations
        ],
    )


@router.delete("/api/chat/history", tags=["Chat"], summary="Delete chat history")
def delete_chat_history_api(db: Session = Depends(get_db)):
    deleted = RAGService(db=db, settings=settings).delete_history()
    return success_response(
        message="Chat history deleted successfully.",
        data={"deleted": deleted},
    )


@router.post("/api/search", tags=["Search"], summary="Semantic knowledge base search")
def search_api(payload: SearchRequest, db: Session = Depends(get_db)):
    try:
        results, history = SearchService(db=db, settings=settings).search(
            query=payload.query,
            top_k=payload.top_k,
        )
    except SearchServiceError as exc:
        return error_response(exc.message, exc.error, exc.status_code)

    return success_response(
        message="Search completed successfully.",
        data={
            "search_id": history.id if history else None,
            "results": [result.__dict__ for result in results],
        },
    )


@router.get("/api/search/history", tags=["Search"], summary="List search history")
def search_history_api(db: Session = Depends(get_db)):
    history = SearchService(db=db, settings=settings).list_history()
    return success_response(
        message="Search history retrieved successfully.",
        data=[
            SearchHistoryResponse(
                id=item.id,
                query=item.query,
                results=json.loads(item.results_json),
                result_count=item.result_count,
                created_at=item.created_at,
                updated_at=item.updated_at,
            ).model_dump(mode="json")
            for item in history
        ],
    )
