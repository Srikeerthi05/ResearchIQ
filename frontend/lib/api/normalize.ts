import { dedupeCitations, extractInlineCitations } from '@/lib/citations'
import type { AnswerResult, Citation, EvidenceChunk, UploadResult } from '@/lib/types'

/**
 * Backend payloads are normalised here so the UI never depends on the exact
 * response shape. The upload and citation formats are still to be verified
 * during integration, so every extractor is defensive and only reports what
 * is actually present in the payload — nothing is invented.
 */

/**
 * Set to 1 if the backend reports zero-indexed page numbers (e.g. PyPDF / LangChain
 * loaders store `page: 0` for the first page). Verify during integration.
 */
export const PAGE_INDEX_OFFSET = 0

type UnknownRecord = Record<string, unknown>

const isRecord = (value: unknown): value is UnknownRecord =>
  typeof value === 'object' && value !== null && !Array.isArray(value)

function pick<T = unknown>(obj: unknown, keys: string[]): T | undefined {
  if (!isRecord(obj)) return undefined
  for (const key of keys) {
    if (obj[key] !== undefined && obj[key] !== null) return obj[key] as T
  }
  if (isRecord(obj.metadata)) return pick<T>(obj.metadata, keys)
  return undefined
}

const PAGE_KEYS = ['page', 'page_number', 'page_num', 'pageNumber', 'page_label']
const TEXT_KEYS = ['text', 'content', 'page_content', 'chunk', 'chunk_text', 'snippet']
const SCORE_KEYS = ['score', 'rerank_score', 'relevance_score', 'similarity', 'hybrid_score']
const SOURCE_KEYS = ['source', 'filename', 'file_name', 'document', 'title']

function toPage(value: unknown): number | undefined {
  if (typeof value === 'number' && Number.isFinite(value)) {
    return Math.round(value) + PAGE_INDEX_OFFSET
  }
  if (typeof value === 'string') {
    const match = value.match(/(?:page|p\.?|pg\.?)\s*(\d{1,4})/i) ?? value.match(/^\s*(\d{1,4})\s*$/)
    if (match) return Number(match[1]) + PAGE_INDEX_OFFSET
  }
  return undefined
}

function extractPage(item: unknown): number | undefined {
  if (typeof item === 'number' || typeof item === 'string') return toPage(item)
  return toPage(pick(item, PAGE_KEYS))
}

function extractText(item: unknown): string | undefined {
  if (typeof item === 'string') return item
  const text = pick(item, TEXT_KEYS)
  return typeof text === 'string' ? text : undefined
}

function extractScore(item: unknown): number | undefined {
  const score = pick(item, SCORE_KEYS)
  return typeof score === 'number' && Number.isFinite(score) ? score : undefined
}

function extractSource(item: unknown): string | undefined {
  const source = pick(item, SOURCE_KEYS)
  return typeof source === 'string' ? source : undefined
}

function toArray(value: unknown): unknown[] {
  if (Array.isArray(value)) return value
  if (value === undefined || value === null || value === '') return []
  return [value]
}

function normaliseEvidence(payload: UnknownRecord): EvidenceChunk[] {
  const candidates = [
    ...toArray(payload.context_chunks),
    ...(toArray(payload.context_chunks).length ? [] : toArray(payload.retrieved_chunks)),
  ]

  const chunks: EvidenceChunk[] = []
  const seen = new Set<string>()
  candidates.forEach((item, index) => {
    const text = extractText(item)?.trim()
    if (!text || seen.has(text)) return
    seen.add(text)
    chunks.push({
      id: String(pick(item, ['id', 'chunk_id']) ?? `chunk-${index}`),
      text,
      page: extractPage(item),
      score: extractScore(item),
      source: extractSource(item),
    })
  })

  if (chunks.length === 0 && typeof payload.context === 'string' && payload.context.trim()) {
    chunks.push({ id: 'context', text: payload.context.trim() })
  }
  return chunks
}

function normaliseCitations(payload: UnknownRecord, answer: string): Citation[] {
  const fromSources: Citation[] = []
  for (const source of toArray(payload.sources)) {
    const page = extractPage(source)
    if (page !== undefined) {
      fromSources.push({ page, snippet: extractText(source) })
    }
  }
  return dedupeCitations([...fromSources, ...extractInlineCitations(answer)])
}

const NOT_FOUND_PATTERNS = [
  /not (?:be )?(?:found|mentioned|provided|available|stated|discussed) in the (?:document|paper|context|provided)/i,
  /(?:does|do) not (?:contain|mention|provide|include|discuss)/i,
  /(?:no|insufficient) (?:relevant )?(?:information|context|evidence)/i,
  /(?:i|we) (?:could not|couldn't|cannot|can't|am unable to) (?:find|locate|answer|determine)/i,
  /^\s*i don'?t know/i,
]

export function looksLikeNotFound(answer: string): boolean {
  if (!answer.trim()) return true
  const firstSentence = answer.trim().split(/(?<=[.!?])\s+/)[0]
  return NOT_FOUND_PATTERNS.some((pattern) => pattern.test(firstSentence))
}

export function normaliseAskResponse(payload: unknown): AnswerResult {
  const data = isRecord(payload) ? payload : {}
  const answer = typeof data.answer === 'string' ? data.answer : ''
  const hasNumeric =
    data.numeric_evidence !== undefined ||
    data.numeric_resolution !== undefined ||
    data.numeric_validation !== undefined

  return {
    answer,
    citations: normaliseCitations(data, answer),
    evidence: normaliseEvidence(data),
    numeric: hasNumeric
      ? {
          evidence: data.numeric_evidence,
          resolution: data.numeric_resolution,
          validation: data.numeric_validation,
        }
      : undefined,
    retrievalMethod: typeof data.retrieval_method === 'string' ? data.retrieval_method : undefined,
    notFound: looksLikeNotFound(answer),
    origin: 'live',
    raw: payload,
  }
}

export function normaliseUploadResponse(payload: unknown): UploadResult {
  const data = isRecord(payload) ? payload : {}
  const id = pick(data, ['document_id', 'documentId', 'doc_id', 'id', 'file_id'])
  if (id === undefined || (typeof id !== 'string' && typeof id !== 'number')) {
    throw new Error('The backend response did not include a document ID.')
  }
  const pages = pick(data, ['pages', 'page_count', 'num_pages', 'total_pages'])
  return {
    documentId: String(id),
    pageCount: typeof pages === 'number' ? pages : undefined,
    origin: 'live',
    raw: payload,
  }
}
