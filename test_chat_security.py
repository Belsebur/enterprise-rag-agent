from pydantic import ValidationError

from app.api.chat import ChatRequest


def run_test(name, data, should_pass):
    try:
        request = ChatRequest(**data)

        if should_pass:
            print(f"PASS: {name}")
            if name == "Whitespace normalization":
                assert request.question == "What is PostgreSQL?"
        else:
            print(f"FAIL: {name} - Invalid input was accepted")

    except ValidationError:
        if should_pass:
            print(f"FAIL: {name} - Valid input was rejected")
        else:
            print(f"PASS: {name}")


if __name__ == "__main__":

    print("\n========== QUESTION TESTS ==========")

    run_test(
        "Valid question",
        {"question": "What is PostgreSQL?"},
        True
    )

    run_test(
        "Empty question",
        {"question": ""},
        False
    )

    run_test(
        "Whitespace-only question",
        {"question": "     "},
        False
    )

    run_test(
        "Whitespace normalization",
        {"question": "  What is PostgreSQL?  "},
        True
    )

    run_test(
        "Question exceeding 2000 characters",
        {"question": "a" * 2001},
        False
    )

    print("\n========== SIMILARITY TESTS ==========")

    run_test(
        "Minimum similarity zero",
        {"question": "Test", "min_similarity": 0.0},
        True
    )

    run_test(
        "Maximum similarity one",
        {"question": "Test", "min_similarity": 1.0},
        True
    )

    run_test(
        "Similarity below zero",
        {"question": "Test", "min_similarity": -0.1},
        False
    )

    run_test(
        "Similarity above one",
        {"question": "Test", "min_similarity": 1.1},
        False
    )
