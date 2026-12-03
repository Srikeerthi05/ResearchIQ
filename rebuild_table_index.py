
from pathlib import Path

from backend.app.paper_search import (
    build_search_index,
    load_document_index
)

from backend.app.vector_store import vector_store_exists


OLD_DOC = "717f39e24a74403c804d47d69af28a37"

NEW_DOC = "attn_tables_v3"

PDF_PATH = Path("data/uploads") / f"{OLD_DOC}.pdf"


if not PDF_PATH.exists():
    raise FileNotFoundError(PDF_PATH)

if vector_store_exists(NEW_DOC):
    raise FileExistsError(
        f"Index {NEW_DOC} already exists."
    )


print("\nBuilding separate experimental index...\n")

new_index, new_chunks = build_search_index(
    PDF_PATH,
    NEW_DOC
)

old_index, old_chunks = load_document_index(OLD_DOC)

n = len(old_chunks)

assert len(new_chunks) >= n

assert all(
    a["text"] == b["text"]
    and a["page_number"] == b["page_number"]
    for a, b in zip(old_chunks, new_chunks[:n])
), "Original text chunk IDs were not preserved!"

assert all(
    c.get("chunk_type") == "table_row"
    for c in new_chunks[n:]
), "Unexpected chunk type after text chunks!"

assert new_index.ntotal == len(new_chunks)

print("\n" + "=" * 60)
print("INDEX VERIFICATION")
print("=" * 60)

print("Original text chunks:", n)
print("New table rows:", len(new_chunks) - n)
print("Total chunks:", len(new_chunks))
print("FAISS vectors:", new_index.ntotal)

print("\nTABLE ROW POSITIONS:")

for i in range(n, len(new_chunks)):
    print(
        f"Chunk {i} | "
        f"Page {new_chunks[i]['page_number']} | "
        f"{new_chunks[i]['text']}"
    )

print("\nTEXT CHUNK IDs PRESERVED: PASSED")
print("=" * 60)
