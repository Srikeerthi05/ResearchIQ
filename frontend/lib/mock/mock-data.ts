/**
 * MOCK DATA — for UI preview only.
 *
 * Everything in this file describes a fictional paper so the interface can be
 * explored without the backend. None of it is real research, and it is only
 * used when mock mode is enabled (see lib/config.ts and lib/api/index.ts).
 */

export const MOCK_DEMO_BACKEND_ID = 'mock-demo-paper'

export const MOCK_DEMO_DOCUMENT = {
  name: 'Sparse Retrieval Transformers (sample).pdf',
  sizeBytes: 2_480_000,
  pageCount: 12,
}

export interface MockPage {
  title?: string
  heading?: string
  paragraphs: string[]
}

export const MOCK_PAGES: MockPage[] = [
  {
    title: 'Sparse Retrieval Transformers for Long-Document Question Answering',
    heading: 'Abstract',
    paragraphs: [
      'A. Rivera, M. Okafor, L. Chen — Sample Institute for Computational Research',
      'We introduce Sparse Retrieval Transformers (SRT), a sample architecture that combines dense and lexical retrieval with a sparse attention reader for long-document question answering. Across three benchmark suites, SRT improves exact-match accuracy by 6.4 points over a dense-only baseline while reducing inference memory by 38%.',
    ],
  },
  {
    heading: '1. Introduction',
    paragraphs: [
      'Question answering over long scientific documents remains difficult because relevant evidence is often scattered across sections, tables and appendices.',
      'Existing retrieval-augmented systems typically rely on a single retrieval signal, which fails when terminology differs between question and passage.',
    ],
  },
  {
    heading: '2. Related Work',
    paragraphs: [
      'Prior work on retrieval-augmented generation has explored dense passage retrieval, BM25 lexical matching, and learned re-ranking.',
      'Sparse attention mechanisms reduce the quadratic cost of self-attention and have been applied to long-context summarisation.',
    ],
  },
  {
    heading: '3. Method',
    paragraphs: [
      'SRT uses a hybrid retriever that merges BM25 and dense embedding scores with reciprocal rank fusion. The top 20 passages are re-ranked by a cross-encoder before being passed to the reader.',
      'The reader applies block-sparse attention with a window of 512 tokens and 64 global tokens, enabling contexts of up to 32k tokens on a single GPU.',
    ],
  },
  {
    heading: '3.2 Training Setup',
    paragraphs: [
      'Models are fine-tuned for 40k steps with a batch size of 64 and a learning rate of 2e-5 using AdamW. All experiments use three random seeds.',
    ],
  },
  {
    heading: '4. Experiments',
    paragraphs: [
      'We evaluate on three long-document QA benchmarks covering scientific papers, legal filings and technical manuals.',
      'Baselines include a dense-only retriever, a BM25-only retriever and a full-attention reader truncated to 4k tokens.',
    ],
  },
  {
    heading: '5. Results',
    paragraphs: [
      'SRT achieves 71.8 exact match on the scientific-paper benchmark compared to 65.4 for the dense-only baseline, an improvement of 6.4 points.',
      'Peak inference memory falls from 21.3 GB to 13.2 GB (a 38% reduction) owing to block-sparse attention.',
    ],
  },
  {
    heading: '5.2 Ablation Study',
    paragraphs: [
      'Removing the cross-encoder re-ranker reduces exact match by 2.9 points, while removing the lexical retriever reduces it by 3.7 points, indicating that hybrid retrieval contributes most of the gains.',
    ],
  },
  {
    heading: '6. Discussion',
    paragraphs: [
      'Gains are largest for questions whose answers require combining evidence from multiple sections.',
    ],
  },
  {
    heading: '7. Limitations',
    paragraphs: [
      'Our evaluation is restricted to English-language documents. Performance on tables and figures was not assessed, and the cross-encoder adds 120 ms of latency per query.',
    ],
  },
  {
    heading: '8. Conclusion',
    paragraphs: [
      'Hybrid retrieval combined with sparse attention offers a practical path to accurate, memory-efficient long-document question answering.',
    ],
  },
  {
    heading: 'References',
    paragraphs: ['[1] Sample reference list for demonstration purposes.'],
  },
]

export interface MockAnswerTemplate {
  match: RegExp
  answer: string
  sources: { page: number; text: string; score: number }[]
}

export const MOCK_ANSWERS: MockAnswerTemplate[] = [
  {
    match: /summar|overview|about|tl;?dr/i,
    answer: `This paper introduces **Sparse Retrieval Transformers (SRT)**, an architecture for answering questions over long documents [Page 1].

**Core idea**
- A *hybrid retriever* fuses BM25 and dense embedding scores, then re-ranks the top passages with a cross-encoder [Page 4].
- A *block-sparse reader* processes up to 32k tokens on a single GPU [Page 4].

**Headline results**
- +6.4 exact-match points over a dense-only baseline [Page 7].
- 38% lower peak inference memory [Page 7].

The authors conclude that hybrid retrieval plus sparse attention is a practical path to accurate, memory-efficient long-document QA [Page 11].`,
    sources: [
      { page: 1, score: 0.92, text: 'We introduce Sparse Retrieval Transformers (SRT), a sample architecture that combines dense and lexical retrieval with a sparse attention reader for long-document question answering.' },
      { page: 4, score: 0.88, text: 'SRT uses a hybrid retriever that merges BM25 and dense embedding scores with reciprocal rank fusion. The top 20 passages are re-ranked by a cross-encoder before being passed to the reader.' },
      { page: 7, score: 0.84, text: 'SRT achieves 71.8 exact match on the scientific-paper benchmark compared to 65.4 for the dense-only baseline, an improvement of 6.4 points.' },
    ],
  },
  {
    match: /method|approach|architecture|how does|technique/i,
    answer: `The paper uses a **two-stage retrieve-then-read** methodology [Page 4].

1. **Hybrid retrieval** — BM25 and dense embedding scores are merged with reciprocal rank fusion [Page 4].
2. **Re-ranking** — the top 20 passages are re-scored by a cross-encoder [Page 4].
3. **Sparse reading** — a block-sparse attention reader (512-token window, 64 global tokens) consumes the passages [Page 4].

Models are fine-tuned for 40k steps with AdamW at a learning rate of \`2e-5\`, averaged over three seeds [Page 5].`,
    sources: [
      { page: 4, score: 0.94, text: 'SRT uses a hybrid retriever that merges BM25 and dense embedding scores with reciprocal rank fusion. The top 20 passages are re-ranked by a cross-encoder before being passed to the reader.' },
      { page: 4, score: 0.9, text: 'The reader applies block-sparse attention with a window of 512 tokens and 64 global tokens, enabling contexts of up to 32k tokens on a single GPU.' },
      { page: 5, score: 0.81, text: 'Models are fine-tuned for 40k steps with a batch size of 64 and a learning rate of 2e-5 using AdamW. All experiments use three random seeds.' },
    ],
  },
  {
    match: /finding|result|outcome|perform|accura|improv/i,
    answer: `The key findings are:

| Metric | Dense-only baseline | SRT |
| --- | --- | --- |
| Exact match (scientific papers) | 65.4 | **71.8** |
| Peak inference memory | 21.3 GB | **13.2 GB** |

- SRT improves exact match by **6.4 points** [Page 7].
- Memory falls by **38%** thanks to block-sparse attention [Page 7].
- Ablations show the lexical retriever contributes the most (−3.7 EM when removed), followed by the re-ranker (−2.9 EM) [Page 8].`,
    sources: [
      { page: 7, score: 0.95, text: 'SRT achieves 71.8 exact match on the scientific-paper benchmark compared to 65.4 for the dense-only baseline, an improvement of 6.4 points.' },
      { page: 7, score: 0.89, text: 'Peak inference memory falls from 21.3 GB to 13.2 GB (a 38% reduction) owing to block-sparse attention.' },
      { page: 8, score: 0.83, text: 'Removing the cross-encoder re-ranker reduces exact match by 2.9 points, while removing the lexical retriever reduces it by 3.7 points.' },
    ],
  },
  {
    match: /limit|weakness|drawback|shortcoming|future work/i,
    answer: `The authors acknowledge three limitations [Page 10]:

- **Language coverage** — evaluation is restricted to English-language documents.
- **Modalities** — performance on tables and figures was not assessed.
- **Latency** — the cross-encoder re-ranker adds roughly 120 ms per query.`,
    sources: [
      { page: 10, score: 0.96, text: 'Our evaluation is restricted to English-language documents. Performance on tables and figures was not assessed, and the cross-encoder adds 120 ms of latency per query.' },
    ],
  },
]

export const MOCK_NOT_FOUND_ANSWER =
  "I couldn't find information about this in the document. The retrieved passages don't address the question, so I won't guess."
