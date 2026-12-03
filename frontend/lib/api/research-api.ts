import { API_URL, RETRIEVAL_METHOD } from '@/lib/config'
import { normaliseAskResponse, normaliseUploadResponse } from '@/lib/api/normalize'
import type { ResearchService, UploadOptions } from '@/lib/types'

/**
 * Live client for the existing FastAPI backend.
 *   POST {API_URL}/upload  multipart/form-data  { file }
 *   POST {API_URL}/ask     application/json     { document_id, question, retrieval_method }
 */

export class ApiError extends Error {
  constructor(
    message: string,
    public status?: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

const unreachableMessage = () =>
  `Couldn't reach the ResearchIQ backend at ${API_URL}. Make sure the server is running.`

function errorFromBody(body: unknown, status: number): ApiError {
  let detail: string | undefined
  if (body && typeof body === 'object' && 'detail' in body) {
    const raw = (body as { detail: unknown }).detail
    detail = typeof raw === 'string' ? raw : JSON.stringify(raw)
  }
  return new ApiError(detail || `Request failed with status ${status}.`, status)
}

function parseJson(text: string): unknown {
  try {
    return text ? JSON.parse(text) : null
  } catch {
    return text
  }
}

function uploadDocument(file: File, options: UploadOptions = {}) {
  return new Promise<ReturnType<typeof normaliseUploadResponse>>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    const form = new FormData()
    form.append('file', file)

    xhr.open('POST', `${API_URL}/upload`)
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        options.onProgress?.(Math.round((event.loaded / event.total) * 100))
      }
    }
    xhr.onload = () => {
      const body = parseJson(xhr.responseText)
      if (xhr.status < 200 || xhr.status >= 300) {
        reject(errorFromBody(body, xhr.status))
        return
      }
      try {
        resolve(normaliseUploadResponse(body))
      } catch (error) {
        reject(error)
      }
    }
    xhr.onerror = () => reject(new ApiError(unreachableMessage()))
    xhr.onabort = () => reject(new DOMException('Upload cancelled', 'AbortError'))

    options.signal?.addEventListener('abort', () => xhr.abort(), { once: true })
    xhr.send(form)
  })
}

async function askQuestion(documentId: string, question: string, signal?: AbortSignal) {
  let response: Response
  try {
    response = await fetch(`${API_URL}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        document_id: documentId,
        question,
        retrieval_method: RETRIEVAL_METHOD,
      }),
      signal,
    })
  } catch (error) {
    if ((error as Error).name === 'AbortError') throw error
    throw new ApiError(unreachableMessage())
  }

  const body = parseJson(await response.text())
  if (!response.ok) throw errorFromBody(body, response.status)
  return normaliseAskResponse(body)
}

export const liveResearchService: ResearchService = {
  origin: 'live',
  uploadDocument,
  askQuestion,
}
