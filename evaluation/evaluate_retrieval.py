
import json
from pathlib import Path

from sqlalchemy import text

from app.core.database import SessionLocal
from app.services.retrieval_service import search_similar_chunks


DATASET_PATH = Path(__file__).resolve().parent / "evaluation_dataset.json"
TOP_K = 5
MIN_SIMILARITY = 0.30
SIMILARITY_THRESHOLDS = [0.30, 0.40, 0.50, 0.60]


def get_document_signatures(db):
    query = text("""
        SELECT
            dc.document_id,
            MD5(
                STRING_AGG(
                    dc.content,
                    E'\\n'
                    ORDER BY dc.chunk_index
                )
            ) AS content_signature
        FROM document_chunks dc
        GROUP BY dc.document_id
    """)

    rows = db.execute(query).mappings().all()

    signatures = {}

    for row in rows:
        document_id = row["document_id"]
        signature = row["content_signature"]

        # Fallback: if no signature exists, keep the physical ID unique.
        signatures[document_id] = signature or f"document-{document_id}"

    return signatures


def evaluate_retrieval():
    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    db = SessionLocal()

    try:
        document_signatures = get_document_signatures(db)

        for threshold in SIMILARITY_THRESHOLDS:
            hits = 0
            reciprocal_ranks = []
            precision_scores = []
            recall_scores = []
            empty_retrieval_checks = []

            print(f"\\n========== THRESHOLD: {threshold:.2f} ==========")

            for case in dataset:
                results = search_similar_chunks(
                    db=db,
                    query=case["question"],
                    limit=TOP_K,
                    min_similarity=threshold
                )

                expected_signatures = {
                    document_signatures[document_id]
                    for document_id in case["expected_document_ids"]
                    if document_id in document_signatures
                }

                unique_results = []
                seen_signatures = set()

                for result in results:
                    document_id = result["document_id"]

                    signature = document_signatures.get(
                        document_id,
                        f"document-{document_id}"
                    )

                    if signature in seen_signatures:
                        continue

                    seen_signatures.add(signature)
                    unique_results.append(result)

                retrieved_signatures = [
                    document_signatures.get(
                        result["document_id"],
                        f"document-{result['document_id']}"
                    )
                    for result in unique_results
                ]

                relevant_positions = [
                    index + 1
                    for index, signature in enumerate(retrieved_signatures)
                    if signature in expected_signatures
                ]

                relevant_retrieved = len(relevant_positions)

                if case["answerable"]:
                    hit = relevant_retrieved > 0

                    if hit:
                        hits += 1
                        reciprocal_ranks.append(
                            1 / relevant_positions[0]
                        )
                    else:
                        reciprocal_ranks.append(0.0)

                    precision = relevant_retrieved / TOP_K

                    recall = (
                        relevant_retrieved / len(expected_signatures)
                        if expected_signatures else 0.0
                    )

                    precision_scores.append(precision)
                    recall_scores.append(recall)

                else:
                    hit = False
                    empty_retrieval_checks.append(
                        len(unique_results) == 0
                    )

                    precision = None
                    recall = None

                print(f"\\nCase {case['id']}: {case['question']}")
                print(f"  Answerable: {case['answerable']}")
                print(
                    "  Unique retrieved documents:",
                    [
                        {
                            "document_id": result["document_id"],
                            "similarity": round(
                                float(result["similarity"]), 4
                            )
                        }
                        for result in unique_results
                    ]
                )
                print(f"  Relevant documents: {relevant_retrieved}")
                print(f"  Hit: {hit}")

                if case["answerable"]:
                    print(f"  Precision@{TOP_K}: {precision:.2%}")
                    print(f"  Recall@{TOP_K}: {recall:.2%}")

            answerable_cases = sum(
                1 for case in dataset if case["answerable"]
            )

            if answerable_cases:
                hit_rate = hits / answerable_cases
                mrr = sum(reciprocal_ranks) / answerable_cases
                mean_precision = sum(precision_scores) / answerable_cases
                mean_recall = sum(recall_scores) / answerable_cases
                f1_score = (
                    2 * mean_precision * mean_recall
                    / (mean_precision + mean_recall)
                    if mean_precision + mean_recall > 0
                    else 0.0
                )
            else:
                hit_rate = mrr = mean_precision = mean_recall = f1_score = 0.0

            print("\\n========== RETRIEVAL RESULTS ==========")
            print(f"Threshold: {threshold:.2f}")
            print(f"Answerable questions: {answerable_cases}")
            print(f"Hit Rate@{TOP_K}: {hit_rate:.2%}")
            print(f"MRR: {mrr:.3f}")
            print(f"Precision@{TOP_K}: {mean_precision:.2%}")
            print(f"Recall@{TOP_K}: {mean_recall:.2%}")
            print(f"F1@{TOP_K}: {f1_score:.2%}")

            if empty_retrieval_checks:
                empty_retrieval_rate = (
                    sum(empty_retrieval_checks) / len(empty_retrieval_checks)
                )
                print(
                    "Empty retrieval rate (unanswerable questions): "
                    f"{empty_retrieval_rate:.2%}"
                )

    finally:
        db.close()


if __name__ == "__main__":
    evaluate_retrieval()

