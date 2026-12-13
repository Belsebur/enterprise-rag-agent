
from unittest.mock import MagicMock, call, patch

import pytest

from app.models.document import DocumentChunk
from app.services.vector_service import generate_pending_embeddings


def create_mock_db(chunks):
    db = MagicMock()

    query = db.query.return_value
    filtered = query.filter.return_value
    ordered = filtered.order_by.return_value
    locked = ordered.with_for_update.return_value

    locked.limit.return_value.all.return_value = chunks

    return db, filtered, ordered, locked


def test_batch_limit_locking_and_embedding_assignment():
    fake_chunks = [
        MagicMock(content=f"Chunk content {i}")
        for i in range(100)
    ]

    fake_embeddings = [
        [float(i)] * 384
        for i in range(100)
    ]

    db, filtered_query, ordered_query, locked_query = create_mock_db(fake_chunks)

    with patch(
        "app.services.vector_service.generate_local_embedding",
        side_effect=fake_embeddings
    ) as mock_embedding:

        processed = generate_pending_embeddings(db)

    db.query.assert_called_once_with(DocumentChunk)
    db.query.return_value.filter.assert_called_once()
    filtered_query.order_by.assert_called_once_with(DocumentChunk.id)

    ordered_query.with_for_update.assert_called_once_with(
        skip_locked=True
    )

    locked_query.limit.assert_called_once_with(100)

    locked_query.limit.assert_called_once_with(100)

    assert processed == 100
    assert mock_embedding.call_count == 100

    expected_calls = [
        call(f"Chunk content {i}")
        for i in range(100)
    ]
    assert mock_embedding.call_args_list == expected_calls

    for chunk, embedding in zip(fake_chunks, fake_embeddings):
        assert chunk.embedding == embedding

    db.commit.assert_called_once()
    db.rollback.assert_not_called()


def test_embedding_failure_rolls_back_transaction():
    fake_chunks = [
        MagicMock(content="First chunk"),
        MagicMock(content="Second chunk")
    ]

    db, _, _, _ = create_mock_db(fake_chunks)

    with patch(
        "app.services.vector_service.generate_local_embedding",
        side_effect=[
            [0.1] * 384,
            RuntimeError("Embedding generation failed")
        ]
    ) as mock_embedding:

        with pytest.raises(
            RuntimeError,
            match="Embedding generation failed"
        ):
            generate_pending_embeddings(db)

    assert mock_embedding.call_count == 2
    db.rollback.assert_called_once()
    db.commit.assert_not_called()
