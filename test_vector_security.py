from unittest.mock import MagicMock, patch

from app.services.vector_service import generate_pending_embeddings


def test_batch_limit_and_locking():
    db = MagicMock()

    query = db.query.return_value
    filtered_query = query.filter.return_value
    ordered_query = filtered_query.order_by.return_value
    locked_query = ordered_query.with_for_update.return_value

    fake_chunks = [MagicMock() for _ in range(100)]
    locked_query.limit.return_value.all.return_value = fake_chunks

    with patch(
        "app.services.vector_service.generate_local_embedding",
        return_value=[0.1] * 384
    ):
        processed = generate_pending_embeddings(db)

    assert ordered_query.with_for_update.call_args.kwargs == {
        "skip_locked": True
    }

    assert locked_query.limit.call_args.args == (100,)
    assert processed == 100
    assert db.commit.called

    print("PASS: Row locking with SKIP LOCKED")
    print("PASS: Batch limit is 100")
    print("PASS: Exactly 100 chunks processed")
    print("PASS: Database commit executed")


if __name__ == "__main__":
    test_batch_limit_and_locking()
