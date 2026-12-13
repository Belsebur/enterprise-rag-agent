
from sqlalchemy.orm import Session

from app.models.document import DocumentChunk
from app.services.embedding_service import generate_local_embedding


def generate_pending_embeddings(db: Session) -> int:

    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.embedding.is_(None))
        .order_by(DocumentChunk.id)
        .with_for_update(skip_locked=True)
        .limit(100)
        .all()
    )

    processed = 0

    try:
        for chunk in chunks:
            chunk.embedding = generate_local_embedding(chunk.content)
            processed += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return processed
