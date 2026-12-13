
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, field_validator

from app.core.database import SessionLocal
from app.services.retrieval_service import search_similar_chunks
from app.core.security import verify_api_key

router = APIRouter(
    prefix="/search",
    tags=["Search"],
    dependencies=[Depends(verify_api_key)]
)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=5, ge=1, le=20)
    min_similarity: float = Field(default=0.0, ge=0.0, le=1.0)

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Query cannot be empty")

        return value




@router.post("/")
def search_documents(request: SearchRequest):

    db = SessionLocal()

    try:
        results = search_similar_chunks(
            db=db,
            query=request.query,
            limit=request.limit,
            min_similarity=request.min_similarity
        )

        return {
            "query": request.query,
            "results_count": len(results),
            "results": results,
            "min_similarity": request.min_similarity,
            "provider": "local-test"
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
            detail="Search failed"
        )

    finally:
        db.close()
