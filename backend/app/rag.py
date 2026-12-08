 
import re

from backend.app.paper_search import (
    load_document_index,
    search_paper,
    build_bm25_retriever,
    hybrid_search
)

from backend.app.llm import generate_answer

from backend.app.numeric_grounding import (
    normalize_question_terms,
    expand_retrieval_query,
    find_metric_values,
    resolve_numeric_evidence,
    format_ambiguous_answer,
    disagreement_note,
    generate_grounded_numeric_answer,
    guard_context_numbers,
    detect_metric,
    is_numeric_question,
    find_missing_entities,
    not_in_document_answer,
    squash,
)


# Hybrid mode has no similarity score of its own, so it is gated by the dense
# top-1 similarity: below this, nothing in the paper is relevant to the
# question. Deliberately lower than the dense floor (0.30): measured on the
# evaluation set, legitimate hybrid wins scored as low as 0.28 while clearly
# off-topic questions scored <= 0.14. Provisional - re-tune with more data.
HYBRID_FLOOR = 0.25

# Decline questions that name something the paper never mentions
# ("BERT", "Romanian"), whether or not the question is numeric.
# Set to False to restrict the check to numeric questions.
CHECK_ENTITIES_ALL_QUESTIONS = True
# Table rows can be split across a chunk boundary: the label ends one chunk and
# its value starts the next. For a number-heavy chunk that ends without sentence
# punctuation, the next chunk is added too.
FORWARD_EXPAND_TABLES = True
TABLE_NUMBER_THRESHOLD = 12

# Short instructions instead of the long rule list (~350 tokens of every prompt).
COMPACT_PROMPT = True

def expand_with_neighbors(results, all_chunks, window=1):
    """Expand text neighbours; keep structured table rows independent."""
    selected_chunks = {}
    ordered_ids = []

    for result in results:
        chunk_id = result["chunk_id"]
        if all_chunks[chunk_id].get("chunk_type") == "table_row":
            candidate_ids = [chunk_id]
        else:
            start = max(0, chunk_id - window)
            end = min(len(all_chunks), chunk_id + window + 1)
            candidate_ids = [
                idx for idx in range(start, end)
                if all_chunks[idx].get("chunk_type") != "table_row"
            ]

        for idx in candidate_ids:
            if idx not in selected_chunks:
                chunk = all_chunks[idx].copy()
                chunk["chunk_id"] = idx
                selected_chunks[idx] = chunk
                ordered_ids.append(idx)

    return [selected_chunks[idx] for idx in ordered_ids]
def add_forward_neighbors_for_split_tables(context_chunks, all_chunks):
    have = {chunk["chunk_id"] for chunk in context_chunks}
    expanded = []

    for chunk in context_chunks:
        expanded.append(chunk)
        if chunk.get("chunk_type") == "table_row":
            continue

        text = chunk["text"].rstrip()
        next_id = chunk["chunk_id"] + 1

        if (
            next_id < len(all_chunks)
            and next_id not in have
            and all_chunks[next_id].get("chunk_type") != "table_row"
            and not text.endswith((".", "!", "?"))
            and len(re.findall(r"\d+(?:\.\d+)?", text)) >= TABLE_NUMBER_THRESHOLD
        ):
            extra = all_chunks[next_id].copy()
            extra["chunk_id"] = next_id
            expanded.append(extra)
            have.add(next_id)

    return expanded


def build_compact_prompt(question, prompt_context, evidence_text, numeric):
    parts = [
        "Be concise: answer in at most 3 sentences. "
        "You are ResearchIQ, a research paper assistant. "
        "Answer using ONLY the context below. "
        "Answer every part of the question and nothing unrelated. "
        "Cite pages as [Page N]. "
        "If the context does not contain the answer, say so."
    ]

    if numeric:
        parts.append(
            "For numbers: match the exact model, dataset, task and metric asked "
            "about. Read each table row label together with its column header, and "
            "never use a value from a different row, task or dataset. If the value "
            "is not clearly in the context, say so instead of guessing."
        )

    if evidence_text:
        parts.append("Extracted evidence:\n" + evidence_text)

    parts.append(f"CONTEXT:\n{prompt_context}")
    parts.append(f"QUESTION: {question}\nANSWER:")

    return "\n\n".join(parts)

# ----------------------------------------------------------------------
# Prompt-size controls. The deterministic checks (evidence extraction, the
# numeric guard, the disagreement note) always see the FULL context; only the
# text sent to the LLM is trimmed.
# ----------------------------------------------------------------------

MIN_OVERLAP_CHARS = 40

# Optional cap on the context sent to the LLM, in characters. None = no cap:
# only the lossless overlap removal below applies. With a cap, chunks are kept
# in retrieval-priority order and whole chunks are dropped from the end.
# Choose a value with eval_retrieval_only.py, never by guesswork.
MAX_PROMPT_CONTEXT_CHARS = None


def _strip_prefix_overlap(prev_text, text):
    """Drop the start of `text` that merely repeats the end of prev_text."""
    for n in range(min(len(prev_text), len(text)), MIN_OVERLAP_CHARS - 1, -1):
        if prev_text.endswith(text[:n]):
            return text[n:].lstrip()
    return text


def _strip_suffix_overlap(text, next_text):
    """Drop the end of `text` that merely repeats the start of next_text."""
    for n in range(min(len(text), len(next_text)), MIN_OVERLAP_CHARS - 1, -1):
        if text.endswith(next_text[:n]):
            return text[:-n].rstrip()
    return text


def build_prompt_context(context_chunks, max_chars=None, dedupe=True):
    """Strip overlaps only between normal text chunks; preserve table rows."""
    included = {}
    parts = []
    used = 0

    for chunk in context_chunks:
        chunk_id = chunk["chunk_id"]
        text = chunk["text"]
        is_table_row = chunk.get("chunk_type") == "table_row"

        if dedupe and not is_table_row:
            previous = included.get(chunk_id - 1)
            following = included.get(chunk_id + 1)

            if previous is not None and previous.get("chunk_type") != "table_row":
                text = _strip_prefix_overlap(previous["text"], text)

            if following is not None and following.get("chunk_type") != "table_row":
                text = _strip_suffix_overlap(text, following["text"])

            if not text.strip():
                continue

        part = f"[Page {chunk['page_number']} | Chunk {chunk_id}]\n{text}"

        if max_chars and parts and used + len(part) > max_chars:
            break

        included[chunk_id] = chunk
        parts.append(part)
        used += len(part) + 2

    return "\n\n".join(parts)


def extract_direct_numeric_evidence(question, context, require_model=True):
    """
    Find numerical evidence explicitly associated with
    the metric, task and model mentioned in the question.
    """

    question_lower = question.lower()

    # Step 1: Identify the evaluation metric

    metric = detect_metric(question_lower)

    if not metric:
        return []

    # Step 2: Identify the task

    task_match = re.search(
        r"\bon the (.+?)\s+task\b",
        question_lower
    )

    task_phrase = (
        task_match.group(1).strip()
        if task_match else None
    )

    if not task_phrase:
        pair_match = re.search(r"\b[a-z]+-to-[a-z]+\b", question_lower)
        task_phrase = pair_match.group(0) if pair_match else None

    # Step 3: Identify the requested model

    model_match = re.search(
        r"\b([\w-]+)\s*\(([^)]+)\)",
        question_lower
    )

    model_phrase = (
        model_match.group(0)
        if model_match else None
    )

    # Step 4: Prepare evidence collection

    evidence = []
    seen_evidence = set()

    # Split context into individual chunks

    blocks = re.split(
        r"(?=\[Page \d+ \| Chunk \d+\])",
        context
    )

    for block in blocks:

        page_match = re.search(
            r"\[Page (\d+)",
            block
        )

        page = (
            int(page_match.group(1))
            if page_match else None
        )

        # Collapse line breaks / repeated spaces from PDF extraction

        block = re.sub(r"\s+", " ", block)

        # Split into sentences without splitting decimals

        sentences = re.split(
            r"(?<=[.!?])\s+(?=[A-Z])",
            block
        )

        for sentence in sentences:

            sentence_lower = sentence.lower()

            # Require the requested metric

            if not re.search(
                rf"\b{re.escape(metric)}\b",
                sentence_lower
            ):
                continue

            # Require the requested task when available

            if (
                task_phrase
                and squash(task_phrase) not in squash(sentence_lower)
            ):
                continue

            # Require the requested model when available

            if (
                require_model
                and model_phrase
                and squash(model_phrase) not in squash(sentence_lower)
            ):
                continue

            # Extract values reported for the metric
            # (margins such as "by more than 2.0 BLEU" are excluded)

            for found in find_metric_values(sentence_lower, metric):

                value = found["value"]

                evidence_key = (
                    value,
                    page,
                    sentence.strip()
                )

                if evidence_key not in seen_evidence:

                    seen_evidence.add(evidence_key)

                    evidence.append({
                        "value": value,
                        "metric": metric,
                        "strength": found["strength"],
                        "page": page,
                        "text": sentence.strip()
                    })

    return evidence
def normalize_user_query(question):
    question = re.sub(r"\s+", " ", question).strip()
    question = re.sub(r"\bfull\s*form\b", "full form", question, flags=re.I)
    for pattern in (
        r"(?:what\s+is\s+)?(?:the\s+)?full form of\s+([\w-]+)",
        r"([\w-]+)\s+full form",
        r"what does\s+([\w-]+)\s+stand for(?:\s+according to the abstract)?",
        r"expand\s+(?:the\s+acronym\s+)?([\w-]+)",
    ):
        match = re.fullmatch(pattern, question.rstrip("?.! "), re.I)
        if match:
            return f"What does {match.group(1).upper()} stand for?"
    return question


def is_author_query(question):
    return bool(re.fullmatch(
        r"(?:who (?:are|were) (?:the )?(?:co-)?authors(?: of .+)?"
        r"|who (?:wrote|authored) .+"
        r"|(?:list|name|identify) (?:the )?(?:co-)?authors(?: of .+)?"
        r"|(?:the )?(?:co-)?authors(?: of .+)?)",
        question.rstrip("?.! "), re.I
    ))


def overview_intent(question):
    """Recognize document-wide requests, not questions about specific topics."""
    q = re.sub(r"\s+", " ", question.lower()).strip(" ?.!")
    q = re.sub(r"\bwhats\b", "what is", q)
    q = re.sub(r"\babt\b", "about", q)
    doc = r"(?:(?:this|the|current|selected)\s+)?(?:research paper|paper|article|document|study|research|work)"
    patterns = (
        rf"what (?:does|do) {doc} (?:talk about|discuss|cover|explain|present)",
        rf"what is {doc} (?:all )?about",
        rf"(?:please )?(?:summarize|summarise|explain|describe) {doc}(?: briefly| in brief| in (?:simple|easy|plain) (?:words|language|terms))?",
        rf"(?:give me |provide |write )?(?:a |an |the )?(?:brief |short )?(?:summary|overview)(?: of {doc})?",
        rf"what (?:is|are) the (?:main idea|main topic|purpose|objective|aim|main objectives)(?: of {doc})?",
        rf"(?:tell me about|help me understand) {doc}",
        rf"what (?:problem|issue|challenge) does {doc} (?:solve|address|tackle)",
        rf"why was {doc} (?:written|conducted|done)",
        rf"what is new in {doc}",
        r"(?:explain|describe)(?: it)? in (?:simple|easy|plain) (?:words|terms|language)",
        r"tell me the main concept",
    )
    return any(re.fullmatch(pattern, q) for pattern in patterns)


def overview_chunk_ids(all_chunks):
    """Prefer abstract, early introduction and an explicit conclusion heading."""
    text_ids = [i for i, c in enumerate(all_chunks)
                if c.get("chunk_type") != "table_row" and c.get("text", "").strip()]
    if not text_ids:
        return []
    def heading_ids(name):
        pattern = re.compile(rf"(?:^|\n)\s*(?:\d+(?:\.\d+)*\.?\s+)?{name}\b", re.I)
        return [i for i in text_ids if pattern.search(all_chunks[i]["text"])]
    chosen = []
    def add(i):
        if i not in chosen:
            chosen.append(i)
    def add_section(i):
        add(i)
        pos = text_ids.index(i)
        if pos + 1 < len(text_ids):
            add(text_ids[pos + 1])
    abstract = heading_ids("abstract")
    intro = heading_ids("introduction")
    conclusion = heading_ids(r"conclusions?(?: and future work)?")
    if abstract:
        add_section(abstract[0])
    else:
        for i in text_ids[:2]:
            add(i)
    if intro:
        add_section(intro[0])
    else:
        for i in text_ids[:3]:
            add(i)
    # Keep opening evidence even when headings were flattened during extraction.
    for i in text_ids[:3]:
        add(i)
    if conclusion and len(chosen) < 5:
        add(conclusion[-1])
    return chosen[:5]


def targeted_chunk_ids(question, all_chunks):
    """Select explicit definition evidence or paper front matter."""
    if overview_intent(question):
        return overview_chunk_ids(all_chunks)
    if is_author_query(question):
        return [i for i, c in enumerate(all_chunks)
                if c.get("page_number") == 1
                and c.get("chunk_type") != "table_row"][:3]

    match = re.fullmatch(r"What does ([\w-]+) stand for\?", question, re.I)
    if not match:
        return []
    term = re.escape(match.group(1))
    explicit = re.compile(
        rf"\b{term}\b\s*,?\s*(?:which\s+)?"
        rf"(?:stands?\s+for|short\s+for|is\s+an\s+acronym\s+for)", re.I
    )
    # Also recognize long-form (ACRONYM) and ACRONYM (long-form)
    # only when the initials match (allowing common connecting words).
    parens = re.compile(rf"\b{term}\s*\(([^()]{{3,150}})\)|"
                        rf"\((?:{term})\)", re.I)
    target = re.sub(r"[^A-Za-z0-9]", "", match.group(1)).upper()
    hits = []
    for i, chunk in enumerate(all_chunks):
        if chunk.get("chunk_type") == "table_row":
            continue
        text = re.sub(r"\s+", " ", chunk["text"])
        if explicit.search(text):
            hits.append((0, i))
            continue
        for m in parens.finditer(text):
            words = re.findall(r"[A-Za-z0-9]+", m.group(1) or text[max(0, m.start()-150):m.start()])
            for seq in (words, [w for w in words if w.lower() not in {"of", "the", "and", "for", "in", "a", "to"}]):
                if len(seq) >= len(target) and "".join(w[0] for w in seq[-len(target):]).upper() == target:
                    hits.append((1, i))
                    break
            else:
                continue
            break
    return [i for _, i in sorted(hits)][:2]


def prioritize_targeted_chunks(results, all_chunks, ids):
    existing = {r["chunk_id"]: r for r in results}
    selected = [existing.get(i, {**all_chunks[i], "chunk_id": i,
                                "similarity": 0.0, "rrf_score": 0.0,
                                "selection_reason": "targeted_evidence"}) for i in ids]
    return (selected + [r for r in results if r["chunk_id"] not in ids])[:5]


def answer_question(
    question,
    document_id,
    retrieval_method="dense"
):

    question = normalize_user_query(question)
    original_question = question
    question = normalize_question_terms(question)
    question = normalize_user_query(question)
    retrieval_query = expand_retrieval_query(question)
    # Step 1: Load document index

    index, all_chunks = load_document_index(document_id)

    targeted_ids = targeted_chunk_ids(
        original_question if overview_intent(original_question) else question,
        all_chunks
    )

    # Step 2: Retrieve relevant chunks

    if retrieval_method == "dense":

        results = search_paper(
            retrieval_query,
            index,
            all_chunks,
            k=5
        )

        if (
            not targeted_ids and (not results
            or results[0]["similarity"] < 0.30)
        ):
            return {
                "answer": (
                    "I couldn't find relevant information "
                    "in the document to answer this question."
                ),
                "sources": [],
                "context": "",
                "retrieved_chunks": [],
                "context_chunks": [],
                "numeric_evidence": [],
                "retrieval_method": retrieval_method
            }

    elif retrieval_method == "hybrid":

        bm25 = build_bm25_retriever(all_chunks)

        results = hybrid_search(
            retrieval_query,
            index,
            all_chunks,
            bm25,
            k=5
        )

        gate = search_paper(
            question,
            index,
            all_chunks,
            k=1
        )

        if (
            not targeted_ids and (not results
            or not gate
            or gate[0]["similarity"] < HYBRID_FLOOR)
        ):
            return {
                "answer": (
                    "I couldn't find relevant information "
                    "in the document to answer this question."
                ),
                "sources": [],
                "context": "",
                "retrieved_chunks": [],
                "context_chunks": [],
                "numeric_evidence": [],
                "retrieval_method": retrieval_method
            }

    else:
        raise ValueError(
            "Invalid retrieval method. "
            "Choose 'dense' or 'hybrid'."
        )

    # Step 3: Expand retrieved chunks
    if overview_intent(original_question) and targeted_ids:
        results = prioritize_targeted_chunks([], all_chunks, targeted_ids)
    else:
        results = prioritize_targeted_chunks(results, all_chunks, targeted_ids)
    context_chunks = expand_with_neighbors(results, all_chunks, window=0)
    if FORWARD_EXPAND_TABLES:
        context_chunks = add_forward_neighbors_for_split_tables(
            context_chunks, all_chunks
        )
    # Step 4: Debug retrieval and context ordering

    print("\n" + "=" * 50)
    print("RESEARCHIQ RETRIEVAL DEBUG")
    print("=" * 50)

    print(
        "Retrieved chunk order:",
        [r["chunk_id"] for r in results]
    )

    print(
        "Expanded context order:",
        [c["chunk_id"] for c in context_chunks]
    )

    print("=" * 50)

    # Step 5: Prepare context

    context_parts = []

    for chunk in context_chunks:

        context_parts.append(
            f"[Page {chunk['page_number']} | "
            f"Chunk {chunk['chunk_id']}]\n"
            f"{chunk['text']}"
        )

    context = "\n\n".join(context_parts)

    # Shorter text for the LLM prompt (overlap removed, optional cap).
    # Everything deterministic keeps using the full `context`.

    prompt_context = build_prompt_context(
        context_chunks,
        MAX_PROMPT_CONTEXT_CHARS
    )

    # Step 6: Extract direct numerical evidence

    numeric_evidence = (
        extract_direct_numeric_evidence(question, context)
        if is_numeric_question(question)
        else []
)

    print("\nNUMERICAL EVIDENCE:")
    print(numeric_evidence)

    # Convert extracted evidence into readable text

    if numeric_evidence:

        evidence_text = "\n".join(
            [
                f"Value: {item['value']} | "
                f"Metric: {item['metric']} | "
                f"Page: {item['page']} | "
                f"Evidence: {item['text']}"
                for item in numeric_evidence
            ]
        )

    else:

        evidence_text = (
            "No directly matching numerical evidence "
            "was extracted. Do not guess numerical values."
        )

    # Step 7: Build research-paper focused prompt

    prompt = f"""
You are ResearchIQ, an AI research paper assistant.

Answer the user's question using ONLY the research paper
context provided below.

STRICT RULES:

1. Use only information explicitly supported by the context.
2. Never invent facts, numerical values, or conclusions.
3. Answer the exact question without unrelated details.
4. Preserve the paper's technical terminology.
5. Do not confuse different models, datasets, tasks,
   or evaluation metrics.
6. Include page references for factual claims.
7. If evidence is insufficient, say so clearly.

NUMERICAL EVIDENCE RULES:

8. For numerical questions, identify the exact model,
   dataset, task, and metric requested.
9. Associate each numerical value with its corresponding
   label. Never assume nearby numbers belong to the
   same task.
10. When reading tables, interpret row labels and column
    headers together.
11. If multiple values appear, distinguish which value
    answers the exact question.
12. Prefer explicit statements in the paper that directly
    describe the requested result.
13. Check whether other passages independently confirm
    the selected value.
14. If the evidence is ambiguous or contradictory,
    explain the ambiguity rather than guessing.

IMPORTANT NUMERICAL EVIDENCE:

The following evidence was extracted from passages that
match the requested metric, task and model.

{evidence_text}

Use this evidence when answering numerical questions.
Do not substitute a value from a different dataset or task.
The evidence is supporting information, not permission
to invent facts.

ANSWER FORMAT:

- Give a direct answer first.
- Be concise and technically accurate.
- Include relevant page citations in [Page N] format.
- Do not include unsupported explanations.

RESEARCH PAPER CONTEXT:

{prompt_context}

USER QUESTION:

{question}

ANSWER:
"""
    if COMPACT_PROMPT:
        prompt = build_compact_prompt(
            question,
            prompt_context,
            evidence_text if numeric_evidence else None,
            is_numeric_question(question)
        )
    if is_author_query(question):
        prompt += "\nIdentify only the authors of the selected paper from its title/byline. Do not list authors of cited works. If the byline is missing, say so."
    if overview_intent(original_question):
        prompt += ("\nExplain or synthesize the paper using its abstract and introductory "
                   "evidence. An explanation need not appear verbatim in the text. "
                   "Use simple language when requested, cite pages, and do not invent facts.")
    # Step 8: Generate answer. Numeric questions are grounded in the
    # resolved evidence and validated after generation.

    numeric_resolution = resolve_numeric_evidence(numeric_evidence)
    numeric_validation = None

    # A question about something the paper never mentions ("Romanian",
    # "GPT-3", "BERT") cannot be answered from it: decline without spending
    # an LLM call.

    missing_terms = (
        find_missing_entities(question, all_chunks)
        if (CHECK_ENTITIES_ALL_QUESTIONS or is_numeric_question(question))
        else []
    )

    if missing_terms:

        answer = not_in_document_answer(missing_terms)

        numeric_validation = {
            "status": "entity_not_in_document",
            "missing": missing_terms
        }

    elif numeric_resolution["status"] == "resolved":

        answer, numeric_validation = generate_grounded_numeric_answer(
            question,
            numeric_resolution,
            generate_answer
        )

    elif numeric_resolution["status"] == "ambiguous":

        answer = format_ambiguous_answer(numeric_resolution)

    else:

        answer = generate_answer(prompt)

        # Numeric question but no direct evidence: make sure the answer
        # does not contain numbers that are absent from the context.

        if is_numeric_question(question):

            answer, numeric_validation = guard_context_numbers(
                question,
                answer,
                context,
                generate_answer,
                prompt
            )

            # Report (never resolve) disagreement between passages: look at
            # the same task without requiring the model name, and add a note
            # if the values differ. Only for answers that passed the guard.

            if (
                detect_metric(question.lower())
                and numeric_validation["status"] == "context_grounded"
            ):
                note = disagreement_note(
                    extract_direct_numeric_evidence(
                        question,
                        context,
                        require_model=False
                    )
                )

                if note:
                    answer = f"{answer}\n\n{note}"

    # Step 9: Collect source information

    sources = []

    for result in results:

        source = {
            "page": result["page_number"],
            "chunk_id": result["chunk_id"]
        }

        if retrieval_method == "dense":

            source["similarity"] = round(
                result["similarity"], 4
            )

        else:

            source["rrf_score"] = round(
                result["rrf_score"], 6
            )

        sources.append(source)

    # Step 10: Return response

    return {
        "answer": answer,
        "sources": sources,
        "context": context,
        "retrieved_chunks": results,
        "context_chunks": context_chunks,
        "numeric_evidence": numeric_evidence,
        "numeric_resolution": {
            "status": numeric_resolution["status"],
            "values": numeric_resolution["values"]
        },
        "numeric_validation": numeric_validation,
        "retrieval_method": retrieval_method
    }


# Standalone test for numerical evidence extraction

if __name__ == "__main__":

    test_question = (
        "What BLEU score did the Transformer (big) "
        "achieve on the WMT 2014 English-to-German "
        "translation task?"
    )

    test_context = """
    [Page 8 | Chunk 45]
    On the WMT 2014 English-to-German translation task,
    the big transformer model (Transformer (big) in Table 2)
    establishes a new state-of-the-art BLEU score of 28.4.

    [Page 8 | Chunk 46]
    On the WMT 2014 English-to-French translation task,
    our big model achieves a BLEU score of 41.0.
    """

    evidence = extract_direct_numeric_evidence(
        test_question,
        test_context
    )

    print("\nNUMERICAL EVIDENCE TEST")
    print(evidence)