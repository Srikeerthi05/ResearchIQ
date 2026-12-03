
from backend.app.paper_search import load_document_index

OLD_DOC = "717f39e24a74403c804d47d69af28a37"
NEW_DOC = "b0099cd68380453c9fdcd230937636b1"

old_index, old_chunks = load_document_index(OLD_DOC)
new_index, new_chunks = load_document_index(NEW_DOC)

new_text_chunks = [
    c for c in new_chunks
    if c.get("chunk_type") != "table_row"
]

table_rows = [
    c for c in new_chunks
    if c.get("chunk_type") == "table_row"
]

print("=" * 60)
print("BASELINE CONSISTENCY CHECK")
print("=" * 60)

print("Original text chunks:", len(old_chunks))
print("Experimental text chunks:", len(new_text_chunks))
print("Experimental table rows:", len(table_rows))

assert old_index.ntotal == len(old_chunks)
assert new_index.ntotal == len(new_chunks)

assert len(old_chunks) == len(new_text_chunks), (
    "Text chunk counts differ!"
)

mismatches = []

for i, (old, new) in enumerate(
    zip(old_chunks, new_text_chunks)
):
    if (
        old["text"] != new["text"]
        or old["page_number"] != new["page_number"]
    ):
        mismatches.append(i)

print("Mismatched text chunks:", len(mismatches))

if mismatches:
    print("Mismatch positions:", mismatches)
    print("BASELINE CHECK: FAILED")
else:
    print("All text chunks match exactly.")
    print("BASELINE CHECK: PASSED")

print("=" * 60)
