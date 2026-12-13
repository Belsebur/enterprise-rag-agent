
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.database import SessionLocal
from app.services.rag_service import generate_rag_answer

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    min_similarity: float = Field(default=0.30, ge=0.0, le=1.0)


@router.post("/")
def chat(request: ChatRequest):

    db = SessionLocal()

    try:
        result = generate_rag_answer(
            db=db,
            question=request.question,
            min_similarity=request.min_similarity
        )

        return {
            "question": request.question,
            "answer": result["answer"],
            "supported": result["supported"],
            "sources": result["sources"],
            "retrieved_sources": result["retrieved_sources"],
            "min_similarity": result["min_similarity"],
            "provider": "openai"
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Chat processing failed"
        )

    finally:
        db.close()
