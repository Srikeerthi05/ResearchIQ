
from backend.app.paper_search import (
    load_document_index,
    build_bm25_retriever,
    hybrid_search
)

from backend.app.numeric_grounding import (
    normalize_question_terms,
    expand_retrieval_query
)


DOC = "attn_tables_v3"

QUESTIONS = [
    "How many parameters does the Transformer base model have?",
    "How many parameters does the Transformer big model have?",
    "What is the feed-forward dimension of the Transformer big model?",
    "How many attention heads does the Transformer big model have?",
    "What is the dropout rate of the Transformer big model?",
    "How well did the Transformer perform on English constituency parsing in the semi-supervised setting?"
]


index, chunks = load_document_index(DOC)

rows = [
    i for i, c in enumerate(chunks)
    if c.get("chunk_type") == "table_row"
]

print("\n" + "=" * 60)
print("INDEX DIAGNOSTICS")
print("=" * 60)

print(f"Total chunks: {len(chunks)}")
print(f"FAISS vectors: {index.ntotal}")
print(f"Table rows: {len(rows)}")

if index.ntotal != len(chunks):
    raise ValueError("FAISS index and chunks are out of sync.")

print("\nSTRUCTURED TABLE ROWS:\n")

for i in rows:

    print(
        f"Chunk {i} | "
        f"Page {chunks[i]['page_number']}"
    )

    print(chunks[i]["text"])
    print()


bm25 = build_bm25_retriever(chunks)

for q in QUESTIONS:

    q = normalize_question_terms(q)

    results = hybrid_search(
        expand_retrieval_query(q),
        index,
        chunks,
        bm25,
        k=len(chunks)
    )

    positions = {
        r["chunk_id"]: n
        for n, r in enumerate(results, 1)
    }

    print("\n" + "=" * 60)
    print("QUESTION:", q)
    print("=" * 60)

    print("\nTOP 5 RETRIEVED CHUNKS:")

    for rank, r in enumerate(results[:5], 1):

        chunk = chunks[r["chunk_id"]]

        print(
            f"Rank {rank} | "
            f"Chunk {r['chunk_id']} | "
            f"Page {chunk['page_number']} | "
            f"Type: {chunk.get('chunk_type', 'text')}"
        )

    print("\nTABLE ROW RANKINGS:")

    for i in rows:

        r = results[positions[i] - 1]

        print(
            f"Row {i} | "
            f"Fused rank: {positions[i]} | "
            f"Dense rank: {r['dense_rank']} | "
            f"BM25 rank: {r['bm25_rank']}"
        )

print("\nDIAGNOSTICS COMPLETE")
