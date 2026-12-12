
def build_context(results: list[dict]) -> dict:
    """
    Build an ordered RAG context from retrieved document chunks.
    Preserve source metadata for traceability.
    """

    if not results:
        return {
            "context": "",
            "sources": []
        }

    # Preserve retrieval relevance while preparing
    # the selected chunks in document order.
    ordered_results = sorted(
        results,
        key=lambda item: (
            item["document_id"],
            item["chunk_index"]
        )
    )

    context_parts = []
    sources = []
    seen_chunk_ids = set()

    for result in ordered_results:
        chunk_id = result["id"]

        if chunk_id in seen_chunk_ids:
            continue

        seen_chunk_ids.add(chunk_id)

        page = result["page_number"]

        source_label = (
            f"Document: {result['filename']} | "
            f"Document ID: {result['document_id']} | "
            f"Chunk: {result['chunk_index']} | "
            f"Page: {page if page is not None else 'N/A'}"
        )

        context_parts.append(
            f"[{source_label}]\n{result['content']}"
        )

        sources.append({
            "document_id": result["document_id"],
            "filename": result["filename"],
            "chunk_id": chunk_id,
            "chunk_index": result["chunk_index"],
            "page_number": page,
            "similarity": float(result["similarity"])
        })

    return {
        "context": "\n\n".join(context_parts),
        "sources": sources
    }
