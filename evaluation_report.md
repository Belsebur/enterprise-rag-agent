
# Enterprise RAG Agent — Evaluation Report

## 1. Overview

This report documents the evaluation of the Enterprise RAG Agent, focusing on document retrieval, answer generation, and abstention behavior.

The evaluation dataset contains 8 questions:
- 6 answerable questions.
- 2 unanswerable questions.

## 2. Evaluation Configuration

| Parameter | Value |
|---|---|
| Embedding model | paraphrase-multilingual-MiniLM-L12-v2 |
| Embedding dimensions | 384 |
| Database | PostgreSQL with pgvector |
| Top-K | 5 |
| Minimum similarity | 0.30 |
| Dataset size | 8 questions |

## 3. Retrieval Evaluation

| Metric | Result |
|---|---:|
| Hit Rate@5 | 100% |
| MRR | 1.000 |
| Answerable query coverage | 100% |

All six answerable questions retrieved at least one expected document.

Note: Conventional Recall@K was not measured. The reported query coverage is a binary measure indicating whether at least one expected document was retrieved.

Unanswerable questions also returned retrieval candidates. This is expected: retrieval similarity alone does not establish whether the documents contain sufficient evidence to answer a question.

## 4. Answer Evaluation

| Metric | Result |
|---|---:|
| Keyword coverage | 100% |
| Answer accuracy | 100% |
| Abstention accuracy | 100% |
| Unsupported answers | 0 |
| Hallucination rate | 0% |

The local evaluation harness produced the expected answers for all six answerable questions and correctly abstained on both unanswerable questions.

## 5. Negative Test

A negative test introduced an unsupported claim about Alembic as the database migration tool.

The evaluation detected the unsupported answer:
- Abstention accuracy decreased to 50%.
- Unsupported answers increased to 1.
- Hallucination rate increased to 50%.

After restoring the expected abstention, the baseline results returned to 100% abstention accuracy and 0% hallucination rate.

## 6. Evaluation Methodology

Retrieval was evaluated against expected document IDs in the dataset.

Answer evaluation used local mock responses, keyword coverage, and a small contradiction heuristic.

No additional OpenAI API calls were made during this evaluation.

## 7. Limitations

- Answer-generation results are based on mock responses, not live LLM outputs.
- The answer correctness heuristic is limited and is not a semantic fact-checker.
- The dataset contains only eight questions and is not representative of broad production workloads.
- Retrieval similarity scores do not independently determine answerability.
- Conventional Recall@K and large-scale retrieval benchmarks remain future improvements.

## 8. Conclusion

The local evaluation pipeline successfully validates the expected retrieval behavior, answer-evaluation logic, and abstention checks for the current dataset.

The results demonstrate that the evaluation scripts work as intended. They should not be interpreted as proof of production-level LLM accuracy or hallucination performance.

## 9. Next Steps

- Expand the evaluation dataset with more documents and varied questions.
- Add semantic evaluation and more robust factual consistency checks.
- Evaluate real model outputs in an appropriately authorized test environment.
- Add security tests for document uploads, API validation, and access controls.
