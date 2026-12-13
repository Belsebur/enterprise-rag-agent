import pytest
from pydantic import ValidationError

from app.api.chat import ChatRequest


@pytest.mark.parametrize(
    ("data", "should_pass", "expected_question"),
    [
        ({"question": "What is PostgreSQL?"}, True, "What is PostgreSQL?"),
        ({"question": ""}, False, None),
        ({"question": "     "}, False, None),
        (
            {"question": "  What is PostgreSQL?  "},
            True,
            "What is PostgreSQL?"
        ),
        ({"question": "a" * 2001}, False, None),
        (
            {"question": "Test", "min_similarity": 0.0},
            True,
            "Test"
        ),
        (
            {"question": "Test", "min_similarity": 1.0},
            True,
            "Test"
        ),
        (
            {"question": "Test", "min_similarity": -0.1},
            False,
            None
        ),
        (
            {"question": "Test", "min_similarity": 1.1},
            False,
            None
        )
    ]
)
def test_chat_request_validation(data, should_pass, expected_question):
    if should_pass:
        request = ChatRequest(**data)
        assert request.question == expected_question
    else:
        with pytest.raises(ValidationError):
            ChatRequest(**data)
