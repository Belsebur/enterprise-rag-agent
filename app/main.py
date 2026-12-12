from fastapi import FastAPI
from app.api.documents import router as documents_router
from app.api.embeddings import router as embeddings_router
from app.api.search import router as search_router
from app.api.chat import router as chat_router

app = FastAPI(
    title="Enterprise RAG Agent",
    description="Enterprise AI Assistant powered by OpenAI",
    version="0.1.0"
)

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