from time import perf_counter

from fastapi import FastAPI
from fastapi import Request

from app.utils.logging import logger


def register_request_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next):
        start_time = perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            processing_time_ms = (perf_counter() - start_time) * 1000
            logger.info(
                "Request completed: method=%s path=%s status_code=%s duration_ms=%.2f",
                request.method,
                request.url.path,
                status_code,
                processing_time_ms,
            )
