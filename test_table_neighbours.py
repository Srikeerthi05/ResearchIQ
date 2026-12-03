
from backend.app.paper_search import load_document_index

from backend.app.rag import (
    expand_with_neighbors,
    add_forward_neighbors_for_split_tables,
    build_prompt_context
)


DOC = "attn_tables_v2"

index, chunks = load_document_index(DOC)

text_ids = [
    i for i, c in enumerate(chunks)
    if c.get("chunk_type") != "table_row"
]

row_ids = [
    i for i, c in enumerate(chunks)
    if c.get("chunk_type") == "table_row"
]

last_text = text_ids[-1]
first_row = row_ids[0]


# TEST 1: Text must not pull table rows

result = expand_with_neighbors(
    [{"chunk_id": last_text}],
    chunks,
    window=1
)

ids = [c["chunk_id"] for c in result]

assert first_row not in ids
assert last_text in ids

print("TEST 1 PASSED:", ids)


# TEST 2: Table rows must remain independent

result = expand_with_neighbors(
    [{"chunk_id": first_row}],
    chunks,
    window=1
)

ids = [c["chunk_id"] for c in result]

assert ids == [first_row]

print("TEST 2 PASSED:", ids)


# TEST 3: Forward expansion must skip table rows

boundary_chunk = chunks[last_text].copy()
boundary_chunk["chunk_id"] = last_text

# Force the number-heavy split-table condition
boundary_chunk["text"] = " ".join(
    str(i) for i in range(20)
)

result = add_forward_neighbors_for_split_tables(
    [boundary_chunk],
    chunks
)

ids = [c["chunk_id"] for c in result]

assert ids == [last_text]

print("TEST 3 PASSED:", ids)


# TEST 4: Table rows must remain complete

context_chunks = []

for i in [last_text, first_row, row_ids[1]]:
    chunk = chunks[i].copy()
    chunk["chunk_id"] = i
    context_chunks.append(chunk)

context = build_prompt_context(
    context_chunks,
    dedupe=True
)

for i in [first_row, row_ids[1]]:
    assert chunks[i]["text"] in context

print("TEST 4 PASSED: Complete table rows preserved")


print("\nALL TABLE NEIGHBOUR TESTS PASSED")
