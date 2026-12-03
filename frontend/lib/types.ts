/** Where a piece of data came from. Mock data must never be presented as real. */
export type DataOrigin = 'mock' | 'live'

export type DocumentStatus = 'uploading' | 'processing' | 'ready' | 'error'

export interface ResearchDocument {
  /** Local id used by the UI. */
  id: string
  /** Id returned by the backend `/upload` endpoint (or the mock service). */
  backendId?: string
  name: string
  sizeBytes: number
  status: DocumentStatus
  /** 0–100, only meaningful while `status === 'uploading'`. */
  progress: number
  error?: string
  /** Object URL of the uploaded PDF, used by the embedded viewer. */
  fileUrl?: string
  pageCount?: number
  uploadedAt: number
  origin: DataOrigin
  /** Demo documents ship with simulated page text instead of a real PDF. */
  isDemo?: boolean
}

export interface Citation {
  page: number
  /** Optional passage the citation points to. */
  snippet?: string
}

export interface EvidenceChunk {
  id: string
  text: string
  page?: number
  score?: number
  source?: string
}

export interface NumericCheck {
  evidence?: unknown
  resolution?: unknown
  validation?: unknown
}

export interface AnswerResult {
  answer: string
  citations: Citation[]
  evidence: EvidenceChunk[]
  numeric?: NumericCheck
  retrievalMethod?: string
  /** True when the backend could not ground an answer in the document. */
  notFound: boolean
  origin: DataOrigin
  /** Unmodified backend payload, kept for debugging during integration. */
  raw?: unknown
}

export type MessageStatus = 'pending' | 'done' | 'error'

export interface UserMessage {
  id: string
  role: 'user'
  content: string
  createdAt: number
}

export interface AssistantMessage {
  id: string
  role: 'assistant'
  /** Question this answer responds to, used for regeneration. */
  question: string
  status: MessageStatus
  result?: AnswerResult
  error?: string
  createdAt: number
}

export type ChatMessage = UserMessage | AssistantMessage

export interface Conversation {
  id: string
  documentId: string
  title: string
  messages: ChatMessage[]
  updatedAt: number
}

export interface UploadOptions {
  onProgress?: (percent: number) => void
  signal?: AbortSignal
}

export interface UploadResult {
  documentId: string
  pageCount?: number
  origin: DataOrigin
  raw?: unknown
}

/** Contract shared by the live API client and the mock service. */
export interface ResearchService {
  origin: DataOrigin
  uploadDocument: (file: File, options?: UploadOptions) => Promise<UploadResult>
  askQuestion: (
    documentId: string,
    question: string,
    signal?: AbortSignal,
  ) => Promise<AnswerResult>
}
