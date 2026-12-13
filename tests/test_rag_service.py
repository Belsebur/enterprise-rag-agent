from unittest.mock import patch

from app.services import rag_service


FAKE_RESULTS = [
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


def test_supported_answer():
    fake_answer = {
        "answer": "PostgreSQL stores document embeddings.",
        "supported": True,
        "used_sources": [101]
    }

    with patch.object(
        rag_service,
        "search_similar_chunks",
        return_value=FAKE_RESULTS
    ) as mocked_search, patch.object(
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
        assert len(result["sources"]) == 1
        assert len(result["retrieved_sources"]) == 2

        mocked_search.assert_called_once()
        mocked_openai.assert_called_once()

        assert mocked_openai.call_args.kwargs["question"] == (
            "Where are embeddings stored?"
        )


def test_unsupported_answer():
    unsupported = {
        "answer": "The documents do not specify this information.",
        "supported": False,
        "used_sources": []
    }

    with patch.object(
        rag_service,
        "search_similar_chunks",
        return_value=FAKE_RESULTS
    ), patch.object(
        rag_service,
        "generate_openai_answer",
        return_value=unsupported
    ) as mocked_openai:

        result = rag_service.generate_rag_answer(
            db=None,
            question="Which migration tool is used?"
        )

        assert result["supported"] is False
        assert result["sources"] == []
        assert len(result["retrieved_sources"]) == 2

        mocked_openai.assert_called_once()


def test_no_retrieved_documents():
    with patch.object(
        rag_service,
        "search_similar_chunks",
        return_value=[]
    ), patch.object(
        rag_service,
        "generate_openai_answer"
    ) as mocked_openai:

        result = rag_service.generate_rag_answer(
            db=None,
            question="What is PostgreSQL?"
        )

        assert result["supported"] is False
        assert result["sources"] == []
        assert result["retrieved_sources"] == []

        mocked_openai.assert_not_called()

