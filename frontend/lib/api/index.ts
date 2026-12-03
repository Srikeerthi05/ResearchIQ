import { liveResearchService } from '@/lib/api/research-api'
import { mockResearchService } from '@/lib/mock/mock-service'
import type { ResearchService } from '@/lib/types'

/** Single switch between the mock layer and the real FastAPI backend. */
export function getResearchService(useMock: boolean): ResearchService {
  return useMock ? mockResearchService : liveResearchService
}

export { ApiError } from '@/lib/api/research-api'
