import json
from unittest.mock import patch, MagicMock

from app.services.openai_service import generate_openai_answer


def test_response(payload, expected_error=None):
    mock_response = MagicMock()
    mock_response.output_text = json.dumps(payload)

    with patch(
        "app.services.openai_service.get_openai_client"
    ) as mock_client:

        mock_client.return_value.responses.create.return_value = mock_response

        try:
            result = generate_openai_answer(
                question="Where are embeddings stored?",
                context="[Document ID: 1] PostgreSQL stores embeddings.",
                source_ids=[101, 102]
            )

            if expected_error:
                print("FAIL: Se esperaba:", expected_error)
            else:
                print("PASS:", result)

        except RuntimeError as error:
            if expected_error and expected_error in str(error):
                print("PASS: Rechazado:", str(error))
            else:
                print("FAIL:", str(error))


tests = [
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
    )
]

for index, (payload, expected_error) in enumerate(tests, start=1):
    print(f"\nPrueba {index}:")
    test_response(payload, expected_error)

print("\nPrueba 7: JSON inválido")

with patch(
    "app.services.openai_service.get_openai_client"
) as mock_client:
    mock_response = MagicMock()
    mock_response.output_text = "{invalid json"

    mock_client.return_value.responses.create.return_value = mock_response

    try:
        generate_openai_answer(
            question="Test",
            context="Test context",
            source_ids=[101]
        )
        print("FAIL: Se aceptó JSON inválido")
    except RuntimeError as error:
        print("PASS:", error)


print("\nPrueba 8: Estructura incorrecta")

with patch(
    "app.services.openai_service.get_openai_client"
) as mock_client:
    mock_response = MagicMock()
    mock_response.output_text = json.dumps(["invalid"])

    mock_client.return_value.responses.create.return_value = mock_response

    try:
        generate_openai_answer(
            question="Test",
            context="Test context",
            source_ids=[101]
        )
        print("FAIL: Se aceptó una estructura incorrecta")
    except RuntimeError as error:
        print("PASS:", error)