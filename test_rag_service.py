from unittest.mock import patch
from app.services import rag_service


fake_results = [
    {
        "id": 101,
        "document_id": 1,
        "filename": "sample.txt",
        "content": "PostgreSQL stores document embeddings.",
        "chunk_index": 0,
        "page_number": None,
        "similarity": 0.85
    },
    {
        "id": 102,
        "document_id": 2,
        "filename": "other.txt",
        "content": "This document discusses unrelated topics.",
        "chunk_index": 0,
        "page_number": None,
        "similarity": 0.65
    }
]

fake_answer = {
    "answer": "PostgreSQL stores document embeddings.",
    "supported": True,
    "used_sources": [101]
}


def test_supported_answer():
    with patch.object(
        rag_service,
        "search_similar_chunks",
        return_value=fake_results
    ), patch.object(
        rag_service,
        "generate_openai_answer",
        return_value=fake_answer
    ) as mocked_openai:

        result = rag_service.generate_rag_answer(
            db=None,
            question="Where are embeddings stored?"
        )

        assert result["supported"] is True
        assert result["sources"][0]["chunk_id"] == 101
        assert len(result["retrieved_sources"]) == 2
        assert mocked_openai.call_count == 1

        print("PASS: Respuesta respaldada y fuentes correctas")


def test_unsupported_answer():
    unsupported = {
        "answer": "The documents do not specify this information.",
        "supported": False,
        "used_sources": []
    }

    with patch.object(
        rag_service,
        "search_similar_chunks",
        return_value=fake_results
    ), patch.object(
        rag_service,
        "generate_openai_answer",
        return_value=unsupported
    ):

        result = rag_service.generate_rag_answer(
            db=None,
            question="Which migration tool is used?"
        )

        assert result["supported"] is False
        assert result["sources"] == []
        assert len(result["retrieved_sources"]) == 2

        print("PASS: Abstención y fuentes recuperadas correctas")


if __name__ == "__main__":
    test_supported_answer()
    test_unsupported_answer()