import { dedupeCitations, extractInlineCitations } from '@/lib/citations'
import {
  MOCK_ANSWERS,
  MOCK_DEMO_BACKEND_ID,
  MOCK_NOT_FOUND_ANSWER,
} from '@/lib/mock/mock-data'
import type { AnswerResult, ResearchService, UploadOptions } from '@/lib/types'

/**
 * MOCK SERVICE — simulates the backend for UI preview.
 * Every result is tagged `origin: 'mock'` so the UI can label it clearly.
 */

const wait = (ms: number, signal?: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    const timer = setTimeout(resolve, ms)
    signal?.addEventListener(
      'abort',
      () => {
        clearTimeout(timer)
        reject(new DOMException('Aborted', 'AbortError'))
      },
      { once: true },
    )
  })

async function uploadDocument(file: File, options: UploadOptions = {}) {
  const steps = 12
  for (let step = 1; step <= steps; step++) {
    await wait(90 + Math.random() * 90, options.signal)
    options.onProgress?.(Math.round((step / steps) * 100))
  }
  await wait(900, options.signal)
  return {
    documentId: `mock-${crypto.randomUUID()}`,
    origin: 'mock' as const,
    raw: { mock: true, filename: file.name },
  }
}

export function buildDemoAnswer(question: string): AnswerResult {
  const template = MOCK_ANSWERS.find((candidate) => candidate.match.test(question))
  if (!template) {
    return {
      answer: MOCK_NOT_FOUND_ANSWER,
      citations: [],
      evidence: [],
      notFound: true,
      retrievalMethod: 'hybrid',
      origin: 'mock',
    }
  }
  return {
    answer: template.answer,
    citations: dedupeCitations([
      ...template.sources.map((source) => ({ page: source.page, snippet: source.text })),
      ...extractInlineCitations(template.answer),
    ]),
    evidence: template.sources.map((source, index) => ({
      id: `mock-chunk-${index}`,
      text: source.text,
      page: source.page,
      score: source.score,
      source: 'sample paper',
    })),
    retrievalMethod: 'hybrid',
    notFound: false,
    origin: 'mock',
  }
}

/** For user-uploaded PDFs in mock mode we never pretend to know the content. */
function buildPlaceholderAnswer(): AnswerResult {
  return {
    answer: `This is a **simulated response** — mock mode is on, so your PDF hasn't been analysed.

Switch to the live backend in **Settings → Data source** to get answers grounded in this document with real page citations.`,
    citations: [],
    evidence: [],
    retrievalMethod: 'hybrid',
    notFound: false,
    origin: 'mock',
  }
}

async function askQuestion(documentId: string, question: string, signal?: AbortSignal) {
  await wait(1400 + Math.random() * 900, signal)
  return documentId === MOCK_DEMO_BACKEND_ID
    ? buildDemoAnswer(question)
    : buildPlaceholderAnswer()
}

export const mockResearchService: ResearchService = {
  origin: 'mock',
  uploadDocument,
  askQuestion,
}
