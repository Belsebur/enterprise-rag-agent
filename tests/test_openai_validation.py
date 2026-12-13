import json
import pytest
from unittest.mock import MagicMock, patch

from app.services.openai_service import generate_openai_answer


@pytest.mark.parametrize(
    ("payload", "expected_error"),
    [
        (
            {
                "answer": "PostgreSQL stores embeddings.",
                "supported": True,
                "used_sources": [101]
            },
            None
        ),
        (
            {
                "answer": "PostgreSQL stores embeddings.",
                "supported": True,
                "used_sources": [999]
            },
            "unknown source IDs"
        ),
        (
            {
                "answer": "PostgreSQL stores embeddings.",
                "supported": True,
                "used_sources": [101, 101]
            },
            "Duplicate source IDs"
        ),
        (
            {
                "answer": "No evidence found.",
                "supported": False,
                "used_sources": [101]
            },
            "cannot contain used sources"
        ),
        (
            {
                "answer": "PostgreSQL stores embeddings.",
                "supported": True,
                "used_sources": ["101"]
            },
            "must be integers"
        ),
        (
            {
                "answer": "",
                "supported": True,
                "used_sources": [101]
            },
            "Invalid answer format"
        ),
        (
            {
                "answer": "Unsupported answer.",
                "supported": True,
                "used_sources": []
            },
            "must contain at least one source"
        ),
        (
            {
                "answer": "The documents do not provide this information.",
                "supported": False,
                "used_sources": []
            },
            None
        )
        
    ]
)
def test_response_validation(payload, expected_error):
    mock_response = MagicMock()
    mock_response.output_text = json.dumps(payload)

    with patch(
        "app.services.openai_service.get_openai_client"
    ) as mock_client:

        mock_client.return_value.responses.create.return_value = mock_response

        if expected_error:
            with pytest.raises(RuntimeError, match=expected_error):
                generate_openai_answer(
                    question="Where are embeddings stored?",
                    context="[Document ID: 1] PostgreSQL stores embeddings.",
                    source_ids=[101, 102]
                )
        else:
            result = generate_openai_answer(
                question="Where are embeddings stored?",
                context="[Document ID: 1] PostgreSQL stores embeddings.",
                source_ids=[101, 102]
            )

            assert result["supported"] is payload["supported"]
            assert result["used_sources"] == payload["used_sources"]


def test_invalid_json_response():
    mock_response = MagicMock()
    mock_response.output_text = "{invalid json"

    with patch(
        "app.services.openai_service.get_openai_client"
    ) as mock_client:

        mock_client.return_value.responses.create.return_value = mock_response

        with pytest.raises(RuntimeError):
            generate_openai_answer(
                question="Test",
                context="Test context",
                source_ids=[101]
            )


def test_invalid_response_structure():
    mock_response = MagicMock()
    mock_response.output_text = json.dumps(["invalid"])

    with patch(
        "app.services.openai_service.get_openai_client"
    ) as mock_client:

        mock_client.return_value.responses.create.return_value = mock_response

        with pytest.raises(RuntimeError):
            generate_openai_answer(
                question="Test",
                context="Test context",
                source_ids=[101]
            )
