'use client'

import { FileTextIcon } from 'lucide-react'
import { useResearch } from '@/components/providers/research-provider'
import { cn } from '@/lib/utils'

export function CitationBadge({
  page,
  snippet,
  className,
}: {
  page: number
  snippet?: string
  className?: string
}) {
  const { jumpToPage, viewer } = useResearch()
  const isCurrent = viewer.page === page
  return (
    <button
      type="button"
      onClick={() => jumpToPage(page, snippet)}
      aria-label={`Open page ${page} in the document viewer`}
      className={cn(
        'mx-0.5 inline-flex h-5 translate-y-[-1px] items-center gap-1 rounded-md border border-primary/20 bg-accent px-1.5 align-middle text-[11px] font-medium text-accent-foreground transition-colors',
        'hover:border-primary/50 hover:bg-primary hover:text-primary-foreground focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:outline-none',
        isCurrent && 'border-primary/40',
        className,
      )}
    >
      <FileTextIcon className="size-3" aria-hidden="true" />
      Page {page}
    </button>
  )
}
