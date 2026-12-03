
# ResearchIQ - AI Research Paper Assistant

A local, privacy-focused AI research assistant that enables users to upload research papers, ask natural language questions, and receive evidence-grounded answers with page-level source references.

ResearchIQ combines hybrid Retrieval-Augmented Generation (RAG), structured table extraction, deterministic numerical validation, and a lightweight local language model to improve question-answering reliability without relying on paid LLM APIs.

Built and tested on an 8 GB RAM laptop using CPU-only inference.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?logo=next.js&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Ollama](https://img.shields.io/badge/LLM-Ollama-black)
![RAG](https://img.shields.io/badge/Architecture-Hybrid_RAG-blue)
![Status](https://img.shields.io/badge/Status-Functional_v1-success)

---

## Overview

Large language models can generate convincing answers that are not supported by the source document. This becomes particularly problematic when working with research papers containing numerical results, experimental comparisons, and technical terminology.

ResearchIQ addresses this problem through:

- Hybrid semantic and keyword retrieval.
- Structured extraction of numerical tables.
- Context-aware answer generation.
- Deterministic numerical grounding and validation.
- Relevance-based rejection of unrelated questions.
- Transparent access to retrieved supporting evidence.

The project is built around one principle:

> A small language model becomes more useful when the surrounding retrieval and validation pipeline handles the difficult parts.

---

## Key Results

| Evaluation | Result |
|---|---:|
| End-to-end smoke test across two research papers | 9/10 correct |
| Transformer paper smoke test | 5/5 |
| BERT paper smoke test | 4/5 |
| Structured table retrieval success | 0/5 → 5/5 |
| Targeted table question accuracy | 0/5 → 5/5 |
| Prompt token reduction | 41.5% |
| Original text chunks preserved during table indexing | 81/81 |
| Off-topic rejection in final smoke tests | 2/2 |

These results represent small, manually evaluated test sets and should not be interpreted as general accuracy guarantees.

---

## Features

### Interactive Research Workspace

- PDF upload and document selection.
- Natural language question-answering interface.
- Integrated PDF viewer.
- Page-level source references.
- Expandable supporting evidence.
- Loading indicators during answer generation.
- Clear responses when relevant information cannot be found.

### Hybrid Retrieval

Combines two complementary retrieval methods:

- Dense semantic retrieval using Sentence Transformers and FAISS.
- Sparse keyword retrieval using BM25.
- Reciprocal Rank Fusion (RRF) to combine retrieval rankings.
- Top-5 context retrieval.
- Relevance filtering using dense similarity scores.

### Table-Aware Document Ingestion

Research papers frequently contain important numerical information inside tables. Standard PDF text extraction can flatten rows and columns, making relationships between labels and values difficult to interpret.

ResearchIQ extracts supported table structures using PyMuPDF and converts individual rows into searchable text representations.

Additional processing includes:

- Semantic enrichment of recognized technical abbreviations.
- Explicit numerical units.
- Independent indexing of structured table rows.
- Preservation of original text chunks and chunk IDs.
- Protection against inappropriate neighbor expansion between text and table chunks.

### Numerical Grounding

ResearchIQ applies deterministic validation to numerical questions.

The pipeline attempts to:

- Identify the requested metric.
- Extract candidate numerical evidence.
- Match values to the requested model, task, or dataset.
- Detect conflicting reported values.
- Reject numerical values absent from the retrieved context.
- Retry or fall back when validation fails.

These safeguards reduce unsupported numerical answers but do not guarantee that every value is associated with the correct label.

### Local LLM Inference

Answer generation uses Qwen 2.5 1.5B through Ollama.

- CPU-only inference.
- No paid LLM API required.
- Temperature set to zero.
- Explicit context-window configuration.
- Controlled answer length.
- Local processing of uploaded documents.

Initial model and dependency downloads require an internet connection.

---

## Application Preview

<!-- Add actual ResearchIQ application screenshots here. -->

The interface provides a document sidebar, research chat workspace, supporting evidence section, and integrated PDF viewer.

---

## System Architecture

```mermaid
flowchart TD
    A["Next.js Research Workspace"] --> B["FastAPI Backend"]

    B --> C["PDF Upload"]
    C --> D["PyMuPDF Extraction"]

    D --> E["Text Chunking"]
    D --> F["Structured Table Extraction"]

    F --> G["Semantic Row Enrichment"]

    E --> H["Document Chunks"]
    G --> H

    H --> I["Sentence Transformer Embeddings"]
    I --> J["FAISS Vector Index"]
    H --> K["Stored Chunk Metadata"]

    B --> L["User Question"]
    L --> M["Dense Retrieval"]
    L --> N["BM25 Retrieval"]

    J --> M
    K --> N

    M --> O["Reciprocal Rank Fusion"]
    N --> O

    O --> P{"Relevance Gate"}

    P -- Irrelevant --> Q["Decline Question"]
    P -- Relevant --> R["Context Assembly"]

    R --> S["Entity and Numeric Evidence Checks"]

    S --> T["Grounded Prompt"]
    T --> U["Qwen 2.5 via Ollama"]
    U --> V["Numerical Validation"]

    V --> W["Answer and Source Metadata"]
    Q --> A
    W --> A
```

---

## How It Works

### 1. Document Ingestion

Uploaded research papers are processed using PyMuPDF.

The ingestion pipeline extracts page-level text, creates overlapping text chunks, identifies supported tables, and converts valid table rows into independent searchable representations.

Structured rows are appended after the original text chunks to preserve existing chunk IDs.

### 2. Embeddings and Indexing

Text and structured table chunks are converted into 384-dimensional embeddings using:

`sentence-transformers/all-MiniLM-L6-v2`

Embeddings are stored in a FAISS index, while chunk metadata preserves page numbers, document identifiers, and source text.

### 3. Hybrid Retrieval

When a user submits a question:

1. The question is normalized.
2. Dense semantic search retrieves relevant chunks.
3. BM25 retrieves keyword-relevant chunks.
4. Reciprocal Rank Fusion combines both rankings.
5. The highest-ranked chunks are selected.

A dense similarity relevance gate rejects questions with insufficient document relevance.

The hybrid relevance threshold is currently 0.25. This is a provisional, experimentally selected threshold rather than a universal setting.

### 4. Context Assembly

The system constructs a compact context from retrieved chunks.

To reduce inference overhead:

- General neighbor expansion is disabled.
- Adjacent text overlap is removed.
- Forward expansion is selectively applied to potentially split numerical tables.
- Structured table rows remain independent.

### 5. Numerical Evidence and Validation

Questions involving numerical values are routed through additional grounding checks.

| Evidence condition | System behavior |
|---|---|
| A distinct, sufficiently strong numerical value is identified | Generate a constrained answer and validate it |
| Multiple conflicting values are identified | Report the disagreement |
| No direct numerical evidence is extracted | Generate from retrieved context and check numerical support |
| Unsupported numbers are generated | Retry or return a conservative fallback |
| Requested entity is absent from the document | Decline when detected |

### 6. Answer Generation

The retrieved context and research-focused instructions are passed to the local Qwen model through Ollama.

The API returns the generated answer, retrieved source metadata, supporting context, and available validation information.

Inline citations are requested from the model but are not consistently generated. The source panel provides access to retrieved pages for verification.

---

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | Next.js, React, TypeScript |
| Styling | Tailwind CSS |
| PDF processing | PyMuPDF |
| Embedding model | all-MiniLM-L6-v2 |
| Vector search | FAISS |
| Keyword search | BM25 |
| Retrieval fusion | Reciprocal Rank Fusion |
| Language model | Qwen 2.5 1.5B |
| Local inference | Ollama |
| HTTP client | HTTPX |
| Version control | Git and GitHub |

---

## Project Structure

```text
ResearchIQ/
├── backend/
│   └── app/
│       ├── main.py
│       ├── rag.py
│       ├── paper_search.py
│       ├── pdf_processor.py
│       ├── chunker.py
│       ├── vector_store.py
│       ├── numeric_grounding.py
│       ├── llm.py
│       └── evaluation/
│           ├── evaluation_dataset.json
│           ├── table_regression_experiment.py
│           ├── regression_baseline_v3.json
│           └── regression_table_v3.json
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── hooks/
│   ├── lib/
│   ├── public/
│   └── package.json
│
├── diag_tables.py
├── rebuild_table_index.py
├── test_table_answers.py
├── test_table_neighbours.py
├── verify_baseline.py
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 20+
- npm
- Ollama
- Git
- Approximately 8 GB RAM or more

### 1. Clone the Repository

```bash
git clone https://github.com/Srikeerthi05/ResearchIQ.git
cd ResearchIQ
```

### 2. Set Up the Python Environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

### 3. Set Up Ollama

Install Ollama from:

https://ollama.com/download

Download the language model:

```bash
ollama pull qwen2.5:1.5b
```

Ensure the Ollama service is running.

If it is not already running:

```bash
ollama serve
```

### 4. Start the Backend

From the ResearchIQ root directory:

```bash
python -m uvicorn backend.app.main:app --reload --port 8001
```

Backend:

http://localhost:8001

Interactive API documentation:

http://localhost:8001/docs

### 5. Configure the Frontend

Open a separate terminal:

```bash
cd frontend
npm install
```

Create a file named `.env.local` inside the frontend directory:

```env
NEXT_PUBLIC_API_URL=http://localhost:8001
NEXT_PUBLIC_USE_MOCK=false
```

Start the frontend:

```bash
npm run dev
```

Open:

http://localhost:3000

### 6. Start Researching

1. Upload a research paper in PDF format.
2. Wait for document processing and indexing.
3. Select the uploaded document.
4. Ask a question about the paper.
5. Review the answer and supporting evidence.

The first request may take longer because the embedding model and language model need to load.

---

## Example Questions

ResearchIQ was tested using:

- Attention Is All You Need
- BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding

### Numerical Question

**Question:** How many parameters does the Transformer big model have?

**Answer:** The Transformer big model has 213 million parameters.

### Architecture Question

**Question:** How many attention heads does the Transformer big model have?

**Answer:** The Transformer big model has 16 attention heads.

### Experimental Result

**Question:** What BLEU score did the Transformer big model achieve on English-to-German translation?

**Answer:** The Transformer big model achieved a BLEU score of 28.4.

### Cross-Document Question

**Question:** How many parameters does BERT Large have?

**Answer:** BERT Large has 340 million parameters.

### Off-Topic Question

**Question:** What is the capital of France?

**Response:** I couldn't find relevant information in the document to answer this question.

---

## Evaluation and Experiments

ResearchIQ was developed using iterative retrieval and answer-generation experiments rather than relying only on subjective demonstrations.

### 1. Table-Aware Retrieval Experiment

Five numerical questions were selected to evaluate structured table retrieval.

| Question | Expected value | Before: correct row rank | After: correct row rank |
|---|---:|---:|---:|
| Transformer base parameters | 65 million | 9 | 1 |
| Transformer big parameters | 213 million | 6 | 1 |
| Big model feed-forward dimension | 4096 | 67 | 1 |
| Big model attention heads | 16 | 57 | 1 |
| Big model dropout rate | 0.3 | 37 | 3 |

The correct structured row appeared within the top five results for all five questions after row enrichment and indexing changes.

| Metric | Before | After |
|---|---:|---:|
| Correct row in top 5 | 0/5 | 5/5 |
| Correct row at rank 1 | 0/5 | 4/5 |
| Mean correct-row rank | 35.2 | 1.4 |
| Correct end-to-end answers | 0/5 | 5/5 |

This experiment demonstrates the benefit of making table rows independently searchable and enriching their semantic representation.

### 2. Regression Evaluation

A 15-question evaluation dataset was used to compare the original text-only index with the table-aware index.

Both configurations used the same current answer-generation pipeline.

Manual grading:

- Correct answer: 2 points
- Partially correct answer: 1 point
- Incorrect answer: 0 points

| Metric | Text-only index | Table-aware index |
|---|---:|---:|
| Correct | 10 | 12 |
| Partially correct | 4 | 2 |
| Incorrect | 1 | 1 |
| Manual quality score | 24/30 | 26/30 |

These scores are provisional manual assessments.

No previously correct answer became incorrect under this grading rubric. However, the improvements cannot be attributed exclusively to table ingestion because generation variability and retrieval changes may also contribute.

### 3. Prompt Optimization

The original pipeline expanded neighboring chunks, resulting in longer prompts and increased CPU inference overhead.

Disabling general neighbor expansion reduced the total prompt tokens across a five-question benchmark:

| Configuration | Prompt tokens |
|---|---:|
| Neighbor expansion enabled | 9,678 |
| Neighbor expansion disabled | 5,661 |

**Prompt token reduction: 41.5%.**

Selective forward expansion was retained for potentially split numerical tables.

### 4. End-to-End Smoke Testing

The completed frontend and backend were tested together using two research papers.

| Research paper | Questions | Correct | Pass rate |
|---|---:|---:|---:|
| Attention Is All You Need | 5 | 5 | 100% |
| BERT | 5 | 4 | 80% |
| Combined | 10 | 9 | 90% |

The tests covered:

- Conceptual understanding.
- Numerical extraction.
- Architecture details.
- Experimental results.
- Off-topic rejection.

Both off-topic questions were correctly rejected.

The failed BERT question asked the model to identify the two pre-training tasks. A more specific follow-up mentioning Masked Language Modeling and Next Sentence Prediction was answered correctly.

The original question remains counted as a failure.

### 5. Performance Measurements

Development and testing were performed on:

| Hardware | Specification |
|---|---|
| Laptop | Dell Latitude 7490 |
| Processor | Intel Core i5-8350U |
| CPU cores / threads | 4 / 8 |
| RAM | 8 GB |
| Graphics | Intel UHD Graphics 620 |
| Inference | CPU only |

Local model configuration:

| Setting | Value |
|---|---|
| Model | Qwen 2.5 1.5B |
| Context window | 4096 tokens |
| Maximum generated tokens | 150 |
| Temperature | 0 |
| Seed | 42 |
| CPU threads | 6 |

The five-question table-aware answer test averaged approximately 21.1 seconds per question after excluding the first cold-start request.

A separate regression comparison recorded average response times of 33.83 seconds and 18 seconds. However, prompt-cache reuse affected the comparison, so these measurements are not presented as a controlled speed improvement.

---

## Engineering Decisions

| Challenge | Engineering decision |
|---|---|
| Semantic search misses exact terminology | Combine dense retrieval with BM25 |
| Different retrieval scoring scales | Use Reciprocal Rank Fusion |
| Flattened PDF tables lose row relationships | Extract structured table rows |
| Abbreviated headers reduce retrieval relevance | Add recognized semantic aliases |
| Table ingestion changes original chunk positions | Append table rows after text chunks |
| Long prompts slow CPU inference | Remove redundant overlap and general neighbor expansion |
| Generated numerical hallucinations | Apply deterministic numerical validation |
| Irrelevant questions | Use relevance and entity checks |
| Truncated answers | Increase generation limit from 100 to 150 tokens |
| Difficult-to-diagnose failures | Save retrieval context and evaluation results |

---

## Known Limitations

ResearchIQ is a functional research prototype, not a fully verified scientific question-answering system.

### Numerical Misattribution

The numerical guard can detect values that are absent from retrieved context, but it cannot always detect a valid number associated with the wrong model, metric, or table row.

For example, the Transformer semi-supervised constituency parsing question returned 91.3 instead of 92.7.

The correct structured row ranked 16th in hybrid retrieval and was not included in the top-five retrieved chunks.

### Question-Phrasing Sensitivity

Retrieval and generation quality can vary depending on how a question is phrased.

The BERT pre-training task question initially produced an incorrect answer, while a more specific follow-up was answered correctly.

### Citation Reliability

The model does not consistently generate inline page citations.

The interface exposes retrieved source pages and supporting evidence, but the presence of a source page does not guarantee that every generated claim is supported by that page.

### Table Extraction

Structured table extraction works for supported layouts but may skip complex tables, merged cells, or ambiguous multi-line rows.

Semantic header enrichment currently uses heuristics and does not cover every research domain.

### Model Capacity

A lightweight 1.5B language model has limited reasoning and instruction-following capabilities compared with larger models.

### Evaluation Scope

The current evaluation covers two research papers and relatively small question sets.

Broader testing is required before making claims about general research-paper accuracy.

Users should verify important scientific claims and numerical results against the original paper.

---

## Lessons Learned

- Retrieval quality can be more important than model size for document question answering.
- Relevant evidence and sufficient evidence are not necessarily the same.
- Numerical validation does not automatically establish semantic correctness.
- Structured data should preserve relationships between labels and values.
- Small prompt changes can affect generation behavior.
- Prompt caching can distort latency comparisons.
- Evaluation should distinguish retrieval failures, grounding failures, and generation failures.
- Preserving baseline behavior is important when introducing new retrieval features.
- A working system with documented limitations is more valuable than an endlessly optimized prototype.

---

## Roadmap

### Completed

- [x] PDF ingestion and text chunking
- [x] Sentence Transformer embeddings
- [x] FAISS vector indexing
- [x] BM25 keyword retrieval
- [x] Hybrid retrieval using RRF
- [x] Local LLM integration
- [x] Numerical grounding
- [x] Off-topic rejection
- [x] Structured table extraction
- [x] Table-row semantic enrichment
- [x] Interactive frontend
- [x] PDF viewer and supporting evidence
- [x] Regression evaluation
- [x] Smoke testing across two research papers

### Future Improvements

- [ ] Reliable inline citation validation
- [ ] Table-caption-aware retrieval
- [ ] Broader research-paper evaluation
- [ ] BM25 index caching
- [ ] Optional reranking
- [ ] Improved multi-document workflows
- [ ] Controlled latency benchmarking
- [ ] Containerized deployment
- [ ] Larger optional language models

---

## Author

**Sri Keerthi Bavanila**

B.Tech - Computer Science and Engineering (Data Science)

Interests: AI Engineering, Retrieval-Augmented Generation,
Machine Learning, and Data Science.

GitHub: [@Srikeerthi05](https://github.com/Srikeerthi05)

---

## Acknowledgements

- PyMuPDF
- Sentence Transformers
- FAISS
- Ollama
- Qwen
- FastAPI
- Next.js
- Attention Is All You Need
- BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding

---

ResearchIQ demonstrates the development of an end-to-end local AI application, with an emphasis on retrieval quality, numerical grounding, experimental evaluation, and transparent system limitations.
