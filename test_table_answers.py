
import time

from backend.app.rag import answer_question


DOC = "attn_tables_v3"

questions = [
    (
        "How many parameters does the Transformer base model have?",
        "65 million"
    ),
    (
        "How many parameters does the Transformer big model have?",
        "213 million"
    ),
    (
        "What is the feed-forward dimension of the Transformer big model?",
        "4096"
    ),
    (
        "How many attention heads does the Transformer big model have?",
        "16"
    ),
    (
        "What is the dropout rate of the Transformer big model?",
        "0.3"
    )
]

timings = []

for i, (question, expected) in enumerate(questions, start=1):

    print("\n" + "=" * 65)
    print(f"QUESTION {i}: {question}")
    print("=" * 65)

    start = time.perf_counter()

    result = answer_question(
        question=question,
        document_id=DOC,
        retrieval_method="hybrid"
    )

    elapsed = time.perf_counter() - start
    timings.append(elapsed)

    print("\nEXPECTED:", expected)
    print("ACTUAL:", result["answer"])
    print("SOURCES:", result.get("sources"))
    print("VALIDATION:", result.get("numeric_validation"))

    print(
        "RETRIEVED CHUNKS:",
        [
            c["chunk_id"]
            for c in result.get("retrieved_chunks", [])
        ]
    )

    print(f"RESPONSE TIME: {elapsed:.2f}s")


print("\n" + "=" * 65)
print("TABLE ANSWER EXPERIMENT COMPLETE")
print("=" * 65)

print(f"Total time: {sum(timings):.2f}s")
print(f"Average time: {sum(timings) / len(timings):.2f}s")
