from pydantic import ValidationError
from app.api.search import SearchRequest


def run_test(name, data, should_pass):
    try:
        request = SearchRequest(**data)

        if should_pass:
            if name == "Whitespace normalization":
                assert request.query == "What is PostgreSQL?"

            print(f"PASS: {name}")
        else:
            print(f"FAIL: {name} - Invalid input was accepted")

    except (ValidationError, AssertionError):
        if should_pass:
            print(f"FAIL: {name} - Valid input was rejected")
        else:
            print(f"PASS: {name}")


if __name__ == "__main__":
    run_test(
        "Valid query",
        {"query": "What is PostgreSQL?"},
        True
    )

    run_test(
        "Empty query",
        {"query": ""},
        False
    )

    run_test(
        "Whitespace-only query",
        {"query": "     "},
        False
    )

    run_test(
        "Whitespace normalization",
        {"query": "  What is PostgreSQL?  "},
        True
    )

    run_test(
        "Query exceeding 2000 characters",
        {"query": "a" * 2001},
        False
    )

    run_test(
        "Minimum limit",
        {"query": "test", "limit": 1},
        True
    )

    run_test(
        "Maximum limit",
        {"query": "test", "limit": 20},
        True
    )

    run_test(
        "Limit above maximum",
        {"query": "test", "limit": 21},
        False
    )

    run_test(
        "Similarity below zero",
        {"query": "test", "min_similarity": -0.1},
        False
    )

    run_test(
        "Similarity above one",
        {"query": "test", "min_similarity": 1.1},
        False
    )
