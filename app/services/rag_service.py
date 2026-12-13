
from sqlalchemy.orm import Session

from app.services.context_service import build_context
from app.services.retrieval_service import search_similar_chunks
from app.services.openai_service import generate_openai_answer


def generate_rag_answer(
    db: Session,
    question: str,
    min_similarity: float = 0.30
) -> dict:

    results = search_similar_chunks(
        db=db,
        query=question,
        limit=5,
        min_similarity=min_similarity
    )

    if not results:
        return {
            "answer": "No se encontró información suficientemente relevante.",
            "supported": False,
            "sources": [],
            "retrieved_sources": [],
            "min_similarity": min_similarity
        }

    rag_context = build_context(results)

    if not rag_context["context"].strip():
        return {
            "answer": "No se encontró información suficiente para responder.",
            "supported": False,
            "sources": [],
            "retrieved_sources": [],
            "min_similarity": min_similarity
        }

    source_ids = [
        source["chunk_id"]
        for source in rag_context["sources"]
    ]

    generated = generate_openai_answer(
        question=question,
        context=rag_context["context"],
        source_ids=source_ids
    )

    used_source_ids = set(generated["used_sources"])

    sources = [
        source
        for source in rag_context["sources"]
        if source["chunk_id"] in used_source_ids
    ]

    return {
        "answer": generated["answer"],
        "supported": generated["supported"],
        "sources": sources,
        "retrieved_sources": rag_context["sources"],
        "min_similarity": min_similarity
    }