from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import router
from app.config import get_settings
from app.constants import API_PREFIX
from app.constants import APP_AUTHOR
from app.constants import APP_DESCRIPTION
from app.constants import APP_VERSION
from app.database import Base
from app.database import engine
from app.models import Conversation
from app.models import Document
from app.models import DocumentChunk
from app.models import SearchHistory
from app.middleware import register_request_logging
from app.utils.files import ensure_directories
from app.utils.logging import configure_logging
from app.utils.logging import logger
from app.utils.responses import error_response


settings = get_settings()
configure_logging(settings)
templates = Jinja2Templates(directory="app/templates")
templates.env.globals["app_name"] = settings.app_name
templates.env.globals["app_version"] = APP_VERSION


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_directories([settings.upload_dir, settings.vector_store_dir, settings.log_dir])
    Base.metadata.create_all(bind=engine)
    ensure_document_schema()

    logger.info(
        "Application startup complete: app=%s debug=%s database_url=%s upload_dir=%s vector_store_dir=%s log_dir=%s",
        settings.app_name,
        settings.debug,
        settings.database_url,
        settings.upload_dir,
        settings.vector_store_dir,
        settings.log_dir,
    )
    yield
    logger.info("Application shutdown complete")


def ensure_document_schema() -> None:
    if not settings.database_url.startswith("sqlite"):
        return

    with engine.begin() as connection:
        existing_columns = {
            row[1]
            for row in connection.exec_driver_sql("PRAGMA table_info(documents)").fetchall()
        }

        if "processing_status" not in existing_columns:
            connection.exec_driver_sql(
                "ALTER TABLE documents ADD COLUMN processing_status VARCHAR(50) NOT NULL DEFAULT 'pending'"
            )

        if "processing_error" not in existing_columns:
            connection.exec_driver_sql(
                "ALTER TABLE documents ADD COLUMN processing_error TEXT"
            )


def prefers_json(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    return (
        request.url.path == "/health"
        or request.url.path.startswith(API_PREFIX)
        or "application/json" in accept
    ) and "text/html" not in accept


app = FastAPI(
    title=settings.app_name,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    contact={"name": APP_AUTHOR},
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    debug=settings.debug,
    lifespan=lifespan,
)

register_request_logging(app)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(router)
app.state.api_prefix = API_PREFIX


@app.exception_handler(404)
async def not_found_handler(request: Request, exc: StarletteHTTPException) -> Response:
    logger.info("Not found: path=%s", request.url.path)
    if prefers_json(request):
        return error_response(
            message="Resource not found",
            error="not_found",
            status_code=404,
        )

    return templates.TemplateResponse(
        "errors/404.html",
        {
            "request": request,
            "page_title": "Page not found",
            "active_page": "",
        },
        status_code=404,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    logger.info("Validation error: path=%s error_count=%s", request.url.path, len(exc.errors()))
    return error_response(
        message="Request validation failed",
        error="validation_error",
        status_code=422,
    )


@app.exception_handler(Exception)
async def internal_error_handler(request: Request, exc: Exception) -> Response:
    logger.exception("Unhandled application error: path=%s", request.url.path)
    if prefers_json(request):
        return error_response(
            message="Internal server error",
            error="internal_server_error",
            status_code=500,
        )

    return templates.TemplateResponse(
        "errors/500.html",
        {
            "request": request,
            "page_title": "Server error",
            "active_page": "",
        },
        status_code=500,
    )
