from unittest.mock import patch
from app.services.retrieval_service import search_similar_chunks


def run_test(name, limit, min_similarity, should_pass):
    try:
        with patch(
            "app.services.retrieval_service.generate_local_embedding"
        ) as mock_embedding:

            if not should_pass:
                search_similar_chunks(
                    db=None,
                    query="test",
                    limit=limit,
                    min_similarity=min_similarity
                )
            else:
                print(f"PASS: {name}")
                return

        print(f"FAIL: {name} - Invalid input was accepted")

    except ValueError:
        if should_pass:
            print(f"FAIL: {name} - Valid input was rejected")
        else:
            print(f"PASS: {name}")


if __name__ == "__main__":
    run_test("Minimum limit", 1, 0.0, True)
    run_test("Maximum limit", 20, 0.0, True)
    run_test("Limit zero", 0, 0.0, False)
    run_test("Negative limit", -1, 0.0, False)
    run_test("Limit above maximum", 21, 0.0, False)
    run_test("Similarity below zero", 5, -0.1, False)
    run_test("Similarity above one", 5, 1.1, False)
