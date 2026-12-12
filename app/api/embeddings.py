from fastapi import APIRouter, HTTPException

from app.core.database import SessionLocal
from app.services.vector_service import generate_pending_embeddings

router = APIRouter(prefix="/embeddings", tags=["Embeddings"])


@router.post("/generate")
def generate_embeddings():

    db = SessionLocal()

    try:
        processed = generate_pending_embeddings(db)

        return {
            "message": "Local semantic embeddings generated",
            "chunks_processed": processed,
            "provider": "sentence-transformers-local",
            "model": "paraphrase-multilingual-MiniLM-L12-v2",
            "dimensions": 384
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Embedding generation failed"
        )

    finally:
        db.close()
