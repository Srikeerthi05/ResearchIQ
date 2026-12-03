
from backend.app.paper_search import load_document_index
from backend.app.rag import build_compact_prompt
from backend.app.llm import generate_answer


DOC = "b0099cd68380453c9fdcd230937636b1"

index, chunks = load_document_index(DOC)

tests = [
    (
        57,
        "How many parameters does the Transformer base model have?",
        "65 million"
    ),
    (
        58,
        "How many parameters does the Transformer big model have?",
        "213 million"
    ),
    (
        58,
        "What is the feed-forward dimension of the Transformer big model?",
        "4096"
    ),
    (
        58,
        "How many attention heads does the Transformer big model have?",
        "16"
    ),
    (
        58,
        "What is the dropout rate of the Transformer big model?",
        "0.3"
    )
]

for chunk_id, question, expected in tests:

    chunk = chunks[chunk_id]

    context = (
        f"[Page {chunk['page_number']}]\n"
        f"{chunk['text']}"
    )

    prompt = build_compact_prompt(
        question,
        context,
        None,
        True
    )

    answer = generate_answer(prompt)

    print("\n" + "=" * 60)
    print("QUESTION:", question)
    print("EXPECTED:", expected)
    print("ACTUAL:", answer)
    print("=" * 60)
