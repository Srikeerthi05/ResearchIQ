
from backend.app.evaluation.label_retrieval import (
    build_chunks,
    retrieve_top_chunks
)

from backend.app.embeddings import generate_embeddings

import faiss


CHUNK_SIZE = 100
OVERLAP = 20
TOP_K = 5

QUESTIONS = {
    4: "Why does the Transformer use positional encoding?",
    8: "What three factors do the authors use to compare self-attention, recurrent, and convolutional layers?",
    10: "What datasets were used to train the Transformer for English-to-German and English-to-French translation?"
}


def main():

    print("Building chunks using configuration 100/20...")

    chunks = build_chunks(CHUNK_SIZE, OVERLAP)

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    print("Total chunks:", len(chunks))

    for question_number, question in QUESTIONS.items():

        print("\n" + "=" * 80)
        print(f"QUESTION {question_number}: {question}")
        print("=" * 80)

        results = retrieve_top_chunks(
            question,
            chunks,
            embeddings,
            index
        )

        for rank, result in enumerate(results, start=1):

            print("\n" + "-" * 70)
            print(f"RANK: {rank}")
            print(f"CHUNK ID: {result['chunk_id']}")
            print(f"PAGE: {result['page_number']}")
            print(f"SIMILARITY: {result['similarity']:.4f}")
            print("\nCHUNK TEXT:")
            print(result["text"])
    print("\n\nINSPECTING NEIGHBORING CHUNKS")
    print("=" * 80)

    for chunk_id in [28, 29, 30, 31, 32, 38, 39, 40, 41, 42, 43, 44]:

        if chunk_id < len(chunks):
            chunk = chunks[chunk_id]

            print(f"\nCHUNK ID: {chunk_id}")
            print(f"PAGE: {chunk['page_number']}")
            print("-" * 70)
            print(chunk["text"])
    print("\n\nTARGET CHUNK RANK ANALYSIS")
    print("=" * 80)

    target_chunks = {
        4: [30, 31, 32],
        8: [33],
        10: [39]
    }

    for question_number, question in QUESTIONS.items():

        query_embedding = generate_embeddings([question])
        similarities = embeddings @ query_embedding[0]

        ranked_indices = similarities.argsort()[::-1]

        print(f"\nQUESTION {question_number}")
        print("-" * 70)

        for chunk_id in target_chunks[question_number]:

            rank = list(ranked_indices).index(chunk_id) + 1

            print(
                f"Chunk {chunk_id} | "
                f"Rank: {rank} | "
                f"Similarity: {similarities[chunk_id]:.4f}"
            )

if __name__ == "__main__":
    main()
