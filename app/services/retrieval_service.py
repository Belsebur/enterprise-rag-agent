from sqlalchemy.orm import Session
from sqlalchemy import text

from app.services.embedding_service import generate_local_embedding


def normalize_content(content: str) -> str:
    return " ".join(content.lower().split())


def search_similar_chunks(
    db: Session,
    query: str,
    limit: int = 5,
    min_similarity: float = 0.0
):
    if not 0.0 <= min_similarity <= 1.0:
        raise ValueError(
            "min_similarity must be between 0.0 and 1.0"
        )

    if not 1 <= limit <= 20:
        raise ValueError(
            "limit must be between 1 and 20"
        )

    query_embedding = generate_local_embedding(query)

    sql = text("""
        WITH ranked_chunks AS (
            SELECT
                dc.id,
                dc.document_id,
                d.filename,
                dc.content,
                dc.chunk_index,
                dc.page_number,

                1 - (
                    dc.embedding <=> CAST(:embedding AS vector)
                ) AS similarity,

                ROW_NUMBER() OVER (
                    PARTITION BY
                        regexp_replace(
                            lower(trim(dc.content)),
                            '\\s+',
                            ' ',
                            'g'
                        )
                    ORDER BY
                        dc.embedding <=> CAST(:embedding AS vector)
                ) AS duplicate_rank

            FROM document_chunks dc

            JOIN documents d
                ON d.id = dc.document_id

            WHERE dc.embedding IS NOT NULL
              AND 1 - (
                  dc.embedding <=> CAST(:embedding AS vector)
              ) >= :min_similarity
        )

        SELECT
            id,
            document_id,
            filename,
            content,
            chunk_index,
            page_number,
            similarity

        FROM ranked_chunks

        WHERE duplicate_rank = 1

        ORDER BY similarity DESC

        LIMIT :candidate_limit
    """)

    results = db.execute(
        sql,
        {
            "embedding": str(query_embedding),
            "min_similarity": min_similarity,
            "candidate_limit": min(limit * 3, 60)
        }
    ).mappings().all()

    document_counts = {}
    max_chunks_per_document = 2
    unique_results = []
    seen_contents = set()

    for result in results:
        document_id = result["document_id"]

        current_count = document_counts.get(document_id, 0)

        if current_count >= max_chunks_per_document:
            continue

        normalized = normalize_content(result["content"])

        if normalized in seen_contents:
            continue

        seen_contents.add(normalized)

        document_counts[document_id] = current_count + 1

        unique_results.append(dict(result))

        if len(unique_results) >= limit:
            break

    return unique_results
