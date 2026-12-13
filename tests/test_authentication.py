from unittest.mock import patch
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import verify_api_key
from app.main import app


client = TestClient(app)


def test_protected_endpoints_reject_missing_api_key():
    responses = [
        client.post(
            "/documents/upload",
            files={
                "file": (
                    "test.txt",
                    b"Authentication test",
                    "text/plain"
                )
            }
        ),
        client.post("/embeddings/generate"),
        client.post(
            "/search/",
            json={"query": "authentication test"}
        ),
        client.post(
            "/chat/",
            json={"question": "authentication test"}
        )
    ]

    for response in responses:
        assert response.status_code == 401, (
            f"Expected 401, received {response.status_code}: "
            f"{response.text}"
        )


def test_public_endpoints_remain_accessible():
    root_response = client.get("/")
    health_response = client.get("/health")

    assert root_response.status_code == 200
    assert health_response.status_code == 200


def test_invalid_api_key_is_rejected():
    with pytest.raises(HTTPException) as error:
        verify_api_key("incorrect-api-key")

    assert error.value.status_code == 401


def test_valid_api_key_is_accepted():
    assert verify_api_key(api_key=settings.API_KEY) is True


def test_valid_api_key_through_http():
    with patch(
        "app.api.embeddings.SessionLocal"
    ) as mock_session, patch(
        "app.api.embeddings.generate_pending_embeddings",
        return_value=0
    ):
        response = client.post(
            "/embeddings/generate",
            headers={"X-API-Key": settings.API_KEY}
        )

    assert response.status_code == 200, (
        f"Expected 200, received {response.status_code}: "
        f"{response.text}"
    )

    assert response.json()["chunks_processed"] == 0
    mock_session.return_value.close.assert_called_once()
