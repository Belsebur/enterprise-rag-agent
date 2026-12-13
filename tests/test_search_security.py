import pytest
from pydantic import ValidationError

from app.api.search import SearchRequest


@pytest.mark.parametrize(
    ("data", "should_pass", "expected_query"),
    [
        ({"query": "What is PostgreSQL?"}, True, "What is PostgreSQL?"),
        ({"query": ""}, False, None),
        ({"query": "     "}, False, None),
        (
            {"query": "  What is PostgreSQL?  "},
            True,
            "What is PostgreSQL?"
        ),
        ({"query": "a" * 2001}, False, None),
        ({"query": "test", "limit": 1}, True, "test"),
        ({"query": "test", "limit": 20}, True, "test"),
        ({"query": "test", "limit": 21}, False, None),
        ({"query": "test", "min_similarity": -0.1}, False, None),
        ({"query": "test", "min_similarity": 1.1}, False, None)
    ]
)
def test_search_request_validation(data, should_pass, expected_query):
    if should_pass:
        request = SearchRequest(**data)
        assert request.query == expected_query
    else:
        with pytest.raises(ValidationError):
            SearchRequest(**data)
