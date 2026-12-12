import re
import numpy as np
from sqlalchemy.orm import Session
from app.services.context_service import build_context
from app.services.retrieval_service import search_similar_chunks
from app.services.embedding_service import generate_local_embedding


def normalize_text(text: str) -> str:
    return " ".join(re.findall(r"\b\w+\b", text.lower()))


def extract_sentences(content: str) -> list[str]:
    # Separar también encabezados numerados que aparecen en los PDF.
    parts = re.split(
        r"(?<=[.!?])\s+|(?=\s+\d+\.\s+[A-ZÁÉÍÓÚÑ])",
        content
    )

    sentences = []

    for part in parts:
        sentence = part.strip()

        # Eliminar números de sección al final.
        sentence = re.sub(r"\s+\d+\.\s*$", "", sentence).strip()

        if not sentence:
            continue

        # Excluir encabezados y preguntas del documento.
        if re.match(
            r"^(¿|[0-9]+[.)]\s|Nombre\s*:|Experiencia profesional\b|"
            r"Desarrollo y programación\b|Herramientas de desarrollo\b)",
            sentence,
            re.IGNORECASE
        ):
            continue

        if sentence.endswith("?"):
            continue

        if len(sentence.split()) < 5:
            continue

        sentences.append(sentence)

    return sentences


def semantic_similarity(
    query_embedding: list[float],
    sentence: str
) -> float:
    sentence_embedding = generate_local_embedding(sentence)

    return float(
        np.dot(query_embedding, sentence_embedding)
    )


def generate_local_answer(
    db: Session,
    question: str,
    min_similarity: float = 0.30
) -> dict:

    results = search_similar_chunks(
        db=db,
        query=question,
        limit=5,
        min_similarity=min_similarity
    )

    if not results:
        return {
            "answer": "No se encontró información suficientemente relevante.",
            "sources": [],
            "min_similarity": min_similarity
        }

    query_embedding = generate_local_embedding(question)

    candidates = []

    for result in results:
        sentences = extract_sentences(result["content"])

        for sentence in sentences:
            relevance = semantic_similarity(
                query_embedding,
                sentence
            )

            candidates.append({
                "text": sentence,
                "relevance": relevance,
                "result": result
            })

    if not candidates:
        return {
            "answer": "No se encontró información suficiente para responder.",
            "sources": [],
            "min_similarity": min_similarity
        }

    candidates.sort(
        key=lambda item: item["relevance"],
        reverse=True
    )

    # Evitar incluir oraciones muy alejadas de la mejor coincidencia.
    best_score = candidates[0]["relevance"]
    relevance_threshold = max(0.30, best_score - 0.12)

    selected = []
    seen_sentences = set()

    for candidate in candidates:
        if candidate["relevance"] < relevance_threshold:
            continue

        normalized = normalize_text(candidate["text"])

        if normalized in seen_sentences:
            continue

        seen_sentences.add(normalized)
        selected.append(candidate)

        if len(selected) >= 3:
            break

    if not selected:
        return {
            "answer": "No se encontró información suficiente para responder.",
            "sources": [],
            "min_similarity": min_similarity
        }

    answer = " ".join(item["text"] for item in selected)

    selected_result_ids = {
        item["result"]["id"]
        for item in selected
    }

    selected_results = [
        result
        for result in results
        if result["id"] in selected_result_ids
    ]

    selected_context = build_context(selected_results)

    return {
        "answer": answer,
        "context": selected_context["context"],
        "sources": selected_context["sources"],
        "min_similarity": min_similarity
    }
