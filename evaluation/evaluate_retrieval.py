
import json
from pathlib import Path

from app.core.database import SessionLocal
from app.services.retrieval_service import search_similar_chunks


DATASET_PATH = Path(__file__).resolve().parent / "evaluation_dataset.json"
TOP_K = 5
MIN_SIMILARITY = 0.30


def evaluate_retrieval():
    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    db = SessionLocal()

    hits = 0
    reciprocal_ranks = []
    recall_scores = []
    abstention_checks = []

    try:
        for case in dataset:
            results = search_similar_chunks(
                db=db,
                query=case["question"],
                limit=TOP_K,
                min_similarity=MIN_SIMILARITY
            )

            expected_ids = set(case["expected_document_ids"])
            retrieved_ids = [
                result["document_id"] for result in results
            ]

            relevant_positions = [
                index + 1
                for index, document_id in enumerate(retrieved_ids)
                if document_id in expected_ids
            ]

            if case["answerable"]:
                hit = bool(relevant_positions)

                if hit:
                    hits += 1
                    reciprocal_ranks.append(
                        1 / relevant_positions[0]
                    )
                else:
                    reciprocal_ranks.append(0.0)

                recall = (
                    1.0 if relevant_positions else 0.0
                )

                recall_scores.append(recall)

            else:
                hit = False
                abstention_checks.append(
                    len(results) == 0
                )

            print(f"\nCaso {case['id']}: {case['question']}")
            print(f"  Answerable: {case['answerable']}")
            print(
                "  Documentos recuperados:",
                [
                    {
                        "document_id": result["document_id"],
                        "similarity": round(float(result["similarity"]), 4)
                    }
                    for result in results
                ]
            )
            print(f"  Hit: {hit}")

            if case["answerable"]:
                print(f"  Recall@{TOP_K}: {recall:.2f}")

    finally:
        db.close()

    answerable_cases = sum(
        1 for case in dataset if case["answerable"]
    )

    if answerable_cases:
        hit_rate = hits / answerable_cases
        mrr = sum(reciprocal_ranks) / answerable_cases
        mean_recall = sum(recall_scores) / answerable_cases
    else:
        hit_rate = mrr = mean_recall = 0.0

    print("\n========== RESULTADOS ==========")
    print(f"Preguntas respondibles: {answerable_cases}")
    print(f"Hit Rate@{TOP_K}: {hit_rate:.2%}")
    print(f"MRR: {mrr:.3f}")
    print(f"Recall@{TOP_K}: {mean_recall:.2%}")

    if abstention_checks:
        abstention_rate = (
            sum(abstention_checks) / len(abstention_checks)
        )
        print(f"Abstention retrieval: {abstention_rate:.2%}")


if __name__ == "__main__":
    evaluate_retrieval()

