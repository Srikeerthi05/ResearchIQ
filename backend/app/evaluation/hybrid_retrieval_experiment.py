
import json
import re
from pathlib import Path

import faiss
from rank_bm25 import BM25Okapi

from backend.app.pdf_processor import extract_text_from_pdf
from backend.app.chunker import chunk_text
from backend.app.embeddings import generate_embeddings


PROJECT_ROOT = Path(__file__).resolve().parents[3]

PDF_PATH = (
    PROJECT_ROOT
    / "data"
    / "uploads"
    / "38eef68c88ea4b2d881d3b3969f27aa4.pdf"
)

DATASET_PATH = Path(__file__).resolve().parent / "evaluation_dataset.json"

OUTPUT_PATH = (
    Path(__file__).resolve().parent
    / "hybrid_retrieval_results.json"
)

CHUNK_SIZE = 100
OVERLAP = 20
TOP_K = 5
RRF_K = 60


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


def load_questions():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def build_chunks():
    pages = extract_text_from_pdf(str(PDF_PATH))
    chunks = []

    for page in pages:
        page_chunks = chunk_text(
            page["text"],
            chunk_size=CHUNK_SIZE,
            overlap=OVERLAP
        )

        for chunk in page_chunks:
            chunks.append({
                "page_number": page["page_number"],
                "text": chunk
            })

    return chunks


def build_retrievers(chunks):
    texts = [chunk["text"] for chunk in chunks]

    # Dense retrieval using FAISS
    embeddings = generate_embeddings(texts)

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    # Keyword retrieval using BM25
    tokenized_corpus = [tokenize(text) for text in texts]
    bm25 = BM25Okapi(tokenized_corpus)

    return index, bm25


def hybrid_search(question, chunks, index, bm25):
    query_embedding = generate_embeddings([question])

    # Get dense rankings
    dense_scores, dense_indices = index.search(
        query_embedding,
        len(chunks)
    )

    dense_ranks = {
        int(chunk_id): rank
        for rank, chunk_id in enumerate(dense_indices[0], start=1)
    }

    # Get BM25 rankings
    bm25_scores = bm25.get_scores(tokenize(question))

    bm25_order = sorted(
        range(len(bm25_scores)),
        key=lambda idx: bm25_scores[idx],
        reverse=True
    )

    bm25_ranks = {
        chunk_id: rank
        for rank, chunk_id in enumerate(bm25_order, start=1)
    }

    # Reciprocal Rank Fusion
    fused_scores = {}

    for chunk_id in range(len(chunks)):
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
    )[:TOP_K]

    results = []

    for chunk_id in ranked_chunks:
        results.append({
            "chunk_id": chunk_id,
            "page_number": chunks[chunk_id]["page_number"],
            "rrf_score": fused_scores[chunk_id],
            "dense_rank": dense_ranks[chunk_id],
            "bm25_rank": bm25_ranks[chunk_id],
            "text": chunks[chunk_id]["text"]
        })

    return results


def main():
    print("Building chunks using configuration 100/20...")

    chunks = build_chunks()
    print(f"Total chunks: {len(chunks)}")

    print("\nBuilding FAISS and BM25 retrievers...")
    index, bm25 = build_retrievers(chunks)

    questions = load_questions()
    all_results = []

    for question_number, item in enumerate(questions, start=1):
        question = item["question"]

        print("\n" + "=" * 70)
        print(f"QUESTION {question_number}: {question}")
        print("=" * 70)

        results = hybrid_search(
            question,
            chunks,
            index,
            bm25
        )

        for rank, result in enumerate(results, start=1):
            print(
                f"\nRank {rank} | Chunk {result['chunk_id']} "
                f"| Page {result['page_number']}"
            )
            print(
                f"Dense rank: {result['dense_rank']} "
                f"| BM25 rank: {result['bm25_rank']}"
            )
            print(f"RRF score: {result['rrf_score']:.6f}")
            print(result["text"][:500])

        all_results.append({
            "question_number": question_number,
            "question": question,
            "top_chunks": results
        })

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(all_results, file, indent=4, ensure_ascii=False)

    print("\nHybrid retrieval results saved!")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
