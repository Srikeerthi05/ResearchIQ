# ResearchIQ

A local, research-paper question-answering assistant. Ask a question about a PDF and get a short answer with page citations, generated entirely on your own machine by a small open model (Qwen 2.5 1.5B via Ollama) running on CPU.

ResearchIQ is built around one idea: **a small model is only trustworthy if the pipeline around it does the hard parts.** Retrieval is hybrid, numbers are extracted and validated by deterministic code, and the system declines questions the paper cannot answer instead of guessing.

> Evaluated on *Attention Is All You Need* (15 questions, manually reviewed): **13/15 correct**. The two failures are documented in [Known limitations](#known-limitations).

---

## Features

- **Hybrid retrieval**: dense search (FAISS) combined with keyword search (BM25) using reciprocal rank fusion, top 5 chunks per question.
- **Page-cited answers**: responses cite `[Page N]` so every claim can be checked against the paper.
- **Numeric grounding**: for metric questions ("What BLEU score did the Transformer (big) achieve on EN-DE?"), the system extracts candidate values from the text, resolves them deterministically, and validates the model's answer against the evidence.
- **Safe failure modes**:
  - declines when nothing in the paper is relevant to the question
  - declines when the question names something the paper never mentions (for example "BERT")
  - reports conflicting values instead of silently picking one
  - replaces an answer containing numbers that appear nowhere in the retrieved text
- **Fully local**: no API keys, no data leaves your machine.
- **Measured, not guessed**: an evaluation harness records answers, retrieved chunks and context per question, so failures can be classified offline.

---

## How it works

```mermaid
flowchart LR
    A["Question"] --> B["Hybrid retrieval<br/>FAISS dense + BM25<br/>RRF fusion, top 5"]
    B --> C{"Relevance gate<br/>dense top-1 similarity >= 0.25"}
    C -- no --> X["Decline: nothing relevant<br/>in the document"]
    C -- yes --> D["Context assembly<br/>no neighbor expansion;<br/>forward chunk for split tables"]
    D --> M{"Question names a term<br/>absent from the paper?"}
    M -- yes --> X2["Decline: paper never<br/>mentions this"]
    M -- no --> E{"Direct numeric<br/>evidence found?"}
    E -- yes --> F["Constrained prompt<br/>+ number validation"]
    E -- no --> G["Compact prompt<br/>over retrieved chunks"]
    F --> H["Answer with page citations"]
    G --> H
```

### 1. Retrieval

Each paper is split into chunks and indexed once (FAISS for dense vectors, BM25 for keywords). A question runs through both retrievers and the results are fused with reciprocal rank fusion (RRF). Hybrid mode has no similarity score of its own, so it is gated by the **dense top-1 similarity**: below 0.25, the question is treated as unrelated to the paper. This threshold is provisional and was tuned on the evaluation set.

### 2. Context assembly

Only the retrieved chunks are sent to the model (neighbor expansion `window=0`). One targeted exception: when a retrieved chunk is number-heavy and ends without sentence punctuation (typically a table split across a chunk boundary), the following chunk is added so a label and its value are not separated. Overlap between adjacent chunks is removed from the prompt text; the deterministic checks always see the full context.

### 3. Numeric grounding

For questions that name a metric (BLEU, F1, accuracy, ...) or ask for a quantity ("how many", "how long", ...):

| Situation | Behavior |
|---|---|
| One distinct value in the strongest evidence tier | A short, constrained prompt is used; the answer is validated and retried once; a templated answer built from the evidence is the fallback |
| Several distinct values | The conflicting values are reported with page numbers instead of letting the model choose |
| No direct evidence | The normal prompt is used, then every number in the answer must appear in the retrieved context. "How long" answers must also include a number with a unit of time that appears in the text |

The routing regex that decides whether a question is "numeric" is deliberately narrow. An earlier version treated the words "layers" and "heads" as quantity requests, which sent a conceptual question through the number guard and replaced a good answer with a fallback.

### 4. Generation

The prompt is a short instruction block (answer only from the context, cite pages, be concise, say so if the answer is missing) followed by the context and the question. Generation is capped at `NUM_PREDICT = 150` tokens.

---

## Tech stack

| Component | Technology |
|---|---|
| API | FastAPI |
| Dense retrieval | FAISS + a Hugging Face sentence-embedding model (TODO: name the model) |
| Keyword retrieval | BM25 |
| Fusion | Reciprocal rank fusion |
| LLM | Qwen 2.5 1.5B served by Ollama, CPU only |
| Language | Python |

---

## Project structure

```
ResearchIQ/
├── backend/
│   └── app/
│       ├── rag.py                 # answer_question(): retrieval -> context -> prompt -> answer
│       ├── paper_search.py        # index loading, dense search, BM25, hybrid search
│       ├── numeric_grounding.py   # metric detection, evidence resolution, answer validation
│       ├── llm.py                 # Ollama client, NUM_PREDICT
│       └── evaluation/
│           ├── evaluation_dataset.json   # 15 questions
│           └── results/                  # baseline and final result files
└── README.md
```

TODO: add the remaining modules (API entry point, ingestion) and the evaluation script names.

---

## Getting started

**Prerequisites:** Python 3.10+, [Ollama](https://ollama.com), and enough RAM to run a 1.5B model.

```bash
# 1. Clone and enter the project
git clone https://github.com/Srikeerthi05/ResearchIQ.git   # TODO: confirm repo URL
cd ResearchIQ

# 2. Create a virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt

# 3. Pull the model
ollama pull qwen2.5:1.5b        # TODO: confirm the exact tag you use

# 4. Start the API
uvicorn backend.app.main:app --reload   # TODO: confirm the module path
```

TODO: document how to upload or index a paper and the question endpoint, with an example request and response.

The first request after starting Ollama is slow because the model has to load. Later requests reuse it.

---

## Evaluation

**Setup:** 15 questions on *Attention Is All You Need*, hybrid retrieval, `window=0`, Qwen 2.5 1.5B on CPU. Answers were reviewed manually against the paper. The harness saves, for every question, the generated answer, retrieved chunks, final context and a truncation flag, so each failure can be classified afterwards without rerunning the model:

| Failure type | Question it answers |
|---|---|
| Retrieval | Is the needed fact in the retrieved context at all? |
| Numerical grounding | Is it in the context, but the model attached it to the wrong label? |
| Generation limit | Was the answer cut off by the token cap? |

**Result: 13/15 correct (86.7%).**

### What changed and why

| Change | Reason |
|---|---|
| Neighbor expansion `window=1` -> `window=0` | Smaller prompts: prompt tokens dropped 41.5% (9,678 -> 5,661) on a 5-question benchmark |
| Forward chunk for split tables | A table row can be split across chunks; one value needed for a question was in the next chunk |
| Compact prompt | A long rule list was replaced by short instructions and a conciseness rule |
| `NUM_PREDICT` 100 -> 150 | 4 of 15 answers were cut off mid-sentence in the baseline run |
| Narrower numeric routing | "layers" and "heads" triggered the number guard on a conceptual question |

### Measurements and what they do and don't show

- **Prompt size:** the 41.5% reduction is the reliable number.
- **Where time goes** (baseline run, 15 questions, warm model, the author's CPU): about 16 s prefill, about 9 s generation and about 3 s retrieval overhead per question, for a **27.5 s average**.
- **Speed after the final changes was not measured**, because the final results file did not record timings. No speed improvement is claimed. The 15-20 s target is still open.
- An earlier 5-question timing comparison (198 s -> 101.5 s) was probably flattered by prompt caching and is not used as evidence.

---

## Known limitations

| Question | Failure | Cause |
|---|---|---|
| Q13: regularization techniques | Lists "positional encodings" as a regularization technique | The paper's dropout sentence mentions positional encodings and the 1.5B model misreads it |
| Q15: semi-supervised parsing F1 | Answers 91.3 instead of 92.7 | The correct value is in the retrieved context, but the flattened table row is attached to the wrong label |

The numeric guard blocks numbers that are not in the retrieved text. It does **not** detect a real number that belongs to a different row, column or model, as Q15 shows. A small model also reads flattened PDF tables poorly.

---

## Lessons learned

- **Measure before changing anything.** Saving the retrieved context per question turned "the model is wrong" into three separate, checkable failure types.
- **Fixing one bucket at a time works.** Truncation, a routing false positive and a table-boundary problem looked like one reliability issue but had unrelated causes and fixes.
- **A cheap regex can do real damage.** A broad numeric-intent pattern replaced correct answers; a narrow one fixed it.
- **Know what a guard cannot catch.** Validating that numbers exist in the text is not the same as validating that they belong to the right fact.

---

## Roadmap

- Table-aware ingestion: rewrite table rows as one `label | setting | value` line each
- Cache the BM25 index per document and drop the extra dense search in the hybrid gate
- Record wall time and truncation in every evaluation run
- Test top-k 4, and a larger model reserved for numeric or table questions
- Evaluate on more papers than the one used so far

---

## Author

Sri Keerthi ([@Srikeerthi05](https://github.com/Srikeerthi05))

## License

TODO: choose a license.
