import type { Citation } from '@/lib/types'

/**
 * Matches inline page references such as "[Page 5]", "[p. 5]", "[pg 12]",
 * "[Pages 3-4]" or "(Page 7)". Markdown links like "[Page 5](...)" are skipped.
 */
const INLINE_CITATION =
  /[[(](?:pages?|pp?\.?|pg\.?)\s*(\d{1,4})(?:\s*[-–,&]\s*(\d{1,4}))?[\])](?!\()/gi

export const CITATION_HREF_PREFIX = '#researchiq-page-'

export function extractInlineCitations(text: string): Citation[] {
  const pages: Citation[] = []
  for (const match of text.matchAll(INLINE_CITATION)) {
    const start = Number(match[1])
    const end = match[2] ? Number(match[2]) : undefined
    if (Number.isFinite(start)) pages.push({ page: start })
    if (end && Number.isFinite(end) && end !== start) pages.push({ page: end })
  }
  return pages
}

/** Rewrites inline page references into markdown links the renderer turns into badges. */
export function linkifyCitations(markdown: string): string {
  return markdown.replace(INLINE_CITATION, (_match, start: string, end?: string) => {
    if (end && end !== start) {
      return `[Page ${start}](${CITATION_HREF_PREFIX}${start}) [Page ${end}](${CITATION_HREF_PREFIX}${end})`
    }
    return `[Page ${start}](${CITATION_HREF_PREFIX}${start})`
  })
}

export function parseCitationHref(href?: string): number | null {
  if (!href?.startsWith(CITATION_HREF_PREFIX)) return null
  const page = Number(href.slice(CITATION_HREF_PREFIX.length))
  return Number.isFinite(page) ? page : null
}

export function dedupeCitations(citations: Citation[]): Citation[] {
  const byPage = new Map<number, Citation>()
  for (const citation of citations) {
    if (!Number.isFinite(citation.page) || citation.page < 1) continue
    const existing = byPage.get(citation.page)
    if (!existing || (!existing.snippet && citation.snippet)) {
      byPage.set(citation.page, citation)
    }
  }
  return [...byPage.values()].sort((a, b) => a.page - b.page)
}
