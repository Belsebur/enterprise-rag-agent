
import json
from pathlib import Path


DATASET_PATH = Path(__file__).resolve().parent / "evaluation_dataset.json"

# Respuestas simuladas para probar la evaluaciÃ³n local.
MOCK_ANSWERS = {
    1: {
        "answer": "The Enterprise RAG Agent uses PostgreSQL.",
        "supported": True
    },
    2: {
        "answer": "pgvector stores document embeddings.",
        "supported": True
    },
    3: {
        "answer": "Python is the primary programming language.",
        "supported": True
    },
    4: {
        "answer": "FastAPI is used for developing REST APIs.",
        "supported": True
    },
    5: {
        "answer": "The cloud providers mentioned are AWS and Azure.",
        "supported": True
    },
    6: {
        "answer": "The profile mentions embeddings, retrieval, and vector databases.",
        "supported": True
    },
    7: {
        "answer": "The documents do not specify a database migration tool.",
        "supported": False
    },
    8: {
        "answer": "The documents do not specify a Kubernetes distribution.",
        "supported": False
    }
}


def evaluate_keywords(answer, expected_keywords):
    normalized_answer = answer.lower()

    if not expected_keywords:
        return 1.0

    matches = sum(
        1 for keyword in expected_keywords
        if keyword.lower() in normalized_answer
    )

    return matches / len(expected_keywords)


def evaluate_answer_correctness(answer, expected_keywords):
    normalized_answer = answer.lower()

    contradictions = {
        "postgresql": ["mysql", "mongodb", "sqlite"],
        "python": ["javascript", "java", "golang"],
        "fastapi": ["django", "flask"],
        "aws": ["azure only", "gcp only"],
        "azure": ["aws only", "gcp only"]
    }

    for keyword in expected_keywords:
        keyword_lower = keyword.lower()

        if keyword_lower in contradictions:
            for wrong_term in contradictions[keyword_lower]:
                if wrong_term in normalized_answer:
                    return False

    return all(
        keyword.lower() in normalized_answer
        for keyword in expected_keywords
    )


def evaluate_answers():
    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    dataset_ids = [case["id"] for case in dataset]

    if len(dataset_ids) != len(set(dataset_ids)):
        raise ValueError("Duplicate evaluation case IDs found.")

    missing_answers = set(dataset_ids) - set(MOCK_ANSWERS)

    if missing_answers:
        raise ValueError(
            f"Missing mock answers for cases: {sorted(missing_answers)}"
        )

    extra_answers = set(MOCK_ANSWERS) - set(dataset_ids)

    if extra_answers:
        raise ValueError(
            f"Mock answers without dataset cases: {sorted(extra_answers)}"
        )

    required_fields = {
        "id",
        "question",
        "expected_keywords",
        "answerable"
    }

    for case in dataset:
        missing_fields = required_fields - set(case)

        if missing_fields:
            raise ValueError(
                f"Case {case.get('id')} is missing fields: "
                f"{sorted(missing_fields)}"
            )

        if not isinstance(case["answerable"], bool):
            raise ValueError(
                f"Case {case['id']} has an invalid answerable value."
            )

        if case["answerable"] and not case["expected_keywords"]:
            raise ValueError(
                f"Answerable case {case['id']} has no expected keywords."
            )

        if not case["answerable"] and case["expected_keywords"]:
            raise ValueError(
                f"Unanswerable case {case['id']} must not have expected keywords."
            )

        if not case["answerable"] and case.get("expected_document_ids"):
            raise ValueError(
                f"Unanswerable case {case['id']} must not have expected documents."
            )

    total_keyword_score = 0.0
    correct_answers = 0
    correct_abstentions = 0
    unsupported_answers = 0

    answerable_count = 0
    unanswerable_count = 0

    for case in dataset:
        mock = MOCK_ANSWERS[case["id"]]

        answer = mock["answer"]
        supported = mock["supported"]
        answerable = case["answerable"]

        keyword_score = (
            evaluate_keywords(answer, case["expected_keywords"])
            if answerable
            else None
        )

        if answerable:
            answerable_count += 1
            total_keyword_score += keyword_score

            if (
                evaluate_answer_correctness(
                    answer,
                    case["expected_keywords"]
                )
                and supported
            ):
                correct_answers += 1

        else:
            unanswerable_count += 1

            if not supported:
                correct_abstentions += 1
            else:
                unsupported_answers += 1

        print(f"\nCaso {case['id']}: {case['question']}")
        print(f"  Respuesta: {answer}")
        print(f"  Supported: {supported}")
        if not answerable and supported:
            print("  WARNING: Unsupported answer detected.")
        if keyword_score is not None:
            print(f"  Keyword coverage: {keyword_score:.2%}")
        else:
            print("  Keyword coverage: N/A")

    keyword_coverage = (
        total_keyword_score / answerable_count
        if answerable_count else 0.0
    )

    answer_accuracy = (
        correct_answers / answerable_count
        if answerable_count else 0.0
    )

    abstention_accuracy = (
        correct_abstentions / unanswerable_count
        if unanswerable_count else 0.0
    )

    print("\n========== RESULTADOS ==========")
    print(f"Preguntas respondibles: {answerable_count}")
    print(f"Keyword coverage: {keyword_coverage:.2%}")
    print(f"Answer accuracy: {answer_accuracy:.2%}")
    print(f"Abstention accuracy: {abstention_accuracy:.2%}")
    print(f"Unsupported answers: {unsupported_answers}")

    hallucination_rate = (
        unsupported_answers / unanswerable_count
        if unanswerable_count else 0.0
    )

    print(f"Hallucination rate: {hallucination_rate:.2%}")


if __name__ == "__main__":
    evaluate_answers()

