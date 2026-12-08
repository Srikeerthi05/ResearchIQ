/**
 * Runtime configuration.
 *
 * NEXT_PUBLIC_API_URL  – FastAPI backend base URL (default http://localhost:8001)
 * NEXT_PUBLIC_USE_MOCK – "true" to start in mock mode, "false" to start against the
 *                         real backend. Defaults to mock so the UI can be previewed
 *                         without the backend running.
 */
export const API_URL = (
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001'
).replace(/\/+$/, '')

export const DEFAULT_USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK !== 'false'

export const RETRIEVAL_METHOD = 'hybrid'

/** "true" hides upload controls (public demo serves only preloaded papers). */
export const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === 'true'

export const MAX_UPLOAD_BYTES = 50 * 1024 * 1024
