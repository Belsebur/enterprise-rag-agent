from fastapi import FastAPI, Request
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import _rate_limit_exceeded_handler

from app.core.rate_limiter import limiter

from app.api.documents import router as documents_router
from app.api.embeddings import router as embeddings_router
from app.api.search import router as search_router
from app.api.chat import router as chat_router

from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from fastapi import Depends
from app.core.security import verify_api_key
from sqlalchemy import func
from app.core.database import SessionLocal, check_database_connection
from app.models.document import Document, DocumentChunk
from app.core.metrics import (
    HTTP_REQUESTS_TOTAL,
    HTTP_REQUEST_DURATION
)
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from app.core.logging_config import configure_logging
import logging

configure_logging()
logger = logging.getLogger("enterprise_rag.http")

app = FastAPI(
    title="Enterprise RAG Agent",
    description="Enterprise AI Assistant powered by OpenAI",
    version="0.1.0"
)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

app.add_middleware(SlowAPIMiddleware)


@app.middleware("http")
async def prometheus_metrics_middleware(request: Request, call_next):
    import time

    start_time = time.perf_counter()

    response = await call_next(request)

    duration = time.perf_counter() - start_time

    endpoint = request.url.path

    HTTP_REQUESTS_TOTAL.labels(
        method=request.method,
        endpoint=endpoint,
        status=response.status_code
    ).inc()

    HTTP_REQUEST_DURATION.labels(
        method=request.method,
        endpoint=endpoint
    ).observe(duration)

    logger.info(
        "HTTP request completed",
        extra={
            "method": request.method,
            "endpoint": endpoint,
            "status_code": response.status_code,
            "duration_seconds": round(duration, 6)
        }
    )

    return response


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)


app.include_router(documents_router)
app.include_router(embeddings_router)
app.include_router(search_router)
app.include_router(chat_router)


@app.get("/")
async def root():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "enterprise-rag-agent"
    }

@app.get("/auth/check")
async def auth_check(
    _: bool = Depends(verify_api_key)
):
    return {
        "authenticated": True,
        "message": "API authentication successful"
    }

@app.get("/dashboard/stats")
async def dashboard_stats(
    _: bool = Depends(verify_api_key)
):
    db = SessionLocal()

    try:
        document_count = db.query(
            func.count(Document.id)
        ).scalar()

        indexed_chunks = db.query(
            func.count(DocumentChunk.id)
        ).filter(
            DocumentChunk.embedding.isnot(None)
        ).scalar()

        return {
            "documents": document_count or 0,
            "indexed_chunks": indexed_chunks or 0,
            "database_status": "connected"
        }

    except Exception:
        db.rollback()
        return {
            "documents": 0,
            "indexed_chunks": 0,
            "database_status": "disconnected"
        }

    finally:
        db.close()

@app.get("/metrics")
async def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )