from fastapi import FastAPI, Request
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi import _rate_limit_exceeded_handler

from app.core.rate_limiter import limiter

from app.api.documents import router as documents_router
from app.api.embeddings import router as embeddings_router
from app.api.search import router as search_router
from app.api.chat import router as chat_router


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


app.include_router(documents_router)
app.include_router(embeddings_router)
app.include_router(search_router)
app.include_router(chat_router)


@app.get("/")
async def root():
    return {
        "message": "Enterprise RAG Agent is running",
        "status": "operational"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "enterprise-rag-agent"
    }