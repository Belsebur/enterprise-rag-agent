from unittest.mock import MagicMock, patch

import pytest

from app.services.retrieval_service import search_similar_chunks


@pytest.mark.parametrize(
    ("limit", "min_similarity", "should_pass"),
    [
        (1, 0.0, True),
        (20, 0.0, True),
        (0, 0.0, False),
        (-1, 0.0, False),
        (21, 0.0, False),
        (5, -0.1, False),
        (5, 1.1, False),
    ]
)
def test_retrieval_parameter_validation(
    limit,
    min_similarity,
    should_pass
):
    db = MagicMock()

    mock_results = []

    db.execute.return_value.mappings.return_value.all.return_value = (
        mock_results
    )

    with patch(
        "app.services.retrieval_service.generate_local_embedding",
        return_value=[0.1] * 384
    ) as mock_embedding:

        if should_pass:
            results = search_similar_chunks(
                db=db,
                query="test",
                limit=limit,
                min_similarity=min_similarity
            )

            assert results == []
            mock_embedding.assert_called_once_with("test")
            db.execute.assert_called_once()

            query_parameters = db.execute.call_args.args[1]

            assert query_parameters["min_similarity"] == min_similarity
            assert query_parameters["candidate_limit"] == min(limit * 3, 60)

        else:
            with pytest.raises(ValueError):
                search_similar_chunks(
                    db=db,
                    query="test",
                    limit=limit,
                    min_similarity=min_similarity
                )

            mock_embedding.assert_not_called()
            db.execute.assert_not_called()
