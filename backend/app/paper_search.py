
from pathlib import Path
import re

import faiss
from rank_bm25 import BM25Okapi

from backend.app.pdf_processor import extract_text_from_pdf
from backend.app.chunker import chunk_text
from backend.app.embeddings import generate_embeddings
from backend.app.vector_store import (
    save_vector_store,
    load_vector_store,
    vector_store_exists
)


RRF_K = 60


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())



def build_search_index(pdf_path, document_id):

    print("Extracting text from PDF...")

    pages = extract_text_from_pdf(str(pdf_path))

    all_chunks = []
    table_chunks = []

    for page in pages:

        # Normal text chunks
        chunks = chunk_text(page["text"])

        for chunk in chunks:
            all_chunks.append({
                "document_id": document_id,
                "page_number": page["page_number"],
                "text": chunk
            })

        # Collect structured table rows separately
        for table_row in page.get("table_rows", []):
            table_chunks.append({
                "document_id": document_id,
                "page_number": page["page_number"],
                "text": table_row,
                "chunk_type": "table_row"
            })

    if not all_chunks and not table_chunks:
        raise ValueError(
            "No text chunks found in the PDF."
        )

    print(f"Normal text chunks: {len(all_chunks)}")
    print(f"Structured table rows: {len(table_chunks)}")

    # Append table rows AFTER all normal text chunks
    all_chunks.extend(table_chunks)

    print(f"Total chunks: {len(all_chunks)}")

    print("Generating embeddings...")

    texts = [
        chunk["text"]
        for chunk in all_chunks
    ]

    embeddings = generate_embeddings(texts)

    print("Building FAISS index...")

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    save_vector_store(
        document_id,
        index,
        all_chunks
    )

    print("Document index created successfully!")

    return index, all_chunks


def load_document_index(document_id):

    if not vector_store_exists(document_id):
        raise FileNotFoundError(
            f"No index exists for document: {document_id}"
        )

    return load_vector_store(document_id)


def search_paper(query, index, all_chunks, k=3):

    if index.ntotal == 0:
        return []

    query_embedding = generate_embeddings([query])

    k = min(k, index.ntotal)

    scores, indices = index.search(
        query_embedding,
        k
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx == -1:
            continue

        results.append({
            "document_id": all_chunks[idx]["document_id"],
            "similarity": float(score),
            "page_number": all_chunks[idx]["page_number"],
            "text": all_chunks[idx]["text"],
            "chunk_id": int(idx)
        })

    return results


def build_bm25_retriever(all_chunks):

    tokenized_corpus = [
        tokenize(chunk["text"])
        for chunk in all_chunks
    ]

    return BM25Okapi(tokenized_corpus)


def hybrid_search(
    query,
    index,
    all_chunks,
    bm25,
    k=5
):

    if index.ntotal == 0 or not all_chunks:
        return []

    query_embedding = generate_embeddings([query])

    # Dense rankings
    _, dense_indices = index.search(
        query_embedding,
        len(all_chunks)
    )

    dense_ranks = {
        int(chunk_id): rank
        for rank, chunk_id in enumerate(
            dense_indices[0],
            start=1
        )
    }

    # BM25 rankings
    bm25_scores = bm25.get_scores(tokenize(query))

    bm25_order = sorted(
        range(len(bm25_scores)),
        key=lambda idx: bm25_scores[idx],
        reverse=True
    )

    bm25_ranks = {
        chunk_id: rank
        for rank, chunk_id in enumerate(
            bm25_order,
            start=1
        )
    }

    # Reciprocal Rank Fusion
    fused_scores = {}

    for chunk_id in range(len(all_chunks)):

        dense_rank = dense_ranks[chunk_id]
        bm25_rank = bm25_ranks[chunk_id]

        fused_scores[chunk_id] = (
            1 / (RRF_K + dense_rank)
            + 1 / (RRF_K + bm25_rank)
        )

    ranked_chunks = sorted(
        fused_scores,
        key=fused_scores.get,
        reverse=True
    )[:min(k, len(all_chunks))]

    results = []

    for chunk_id in ranked_chunks:

        chunk = all_chunks[chunk_id]

        results.append({
            "document_id": chunk["document_id"],
            "chunk_id": chunk_id,
            "page_number": chunk["page_number"],
            "text": chunk["text"],
            "rrf_score": fused_scores[chunk_id],
            "dense_rank": dense_ranks[chunk_id],
            "bm25_rank": bm25_ranks[chunk_id]
        })

    return results
