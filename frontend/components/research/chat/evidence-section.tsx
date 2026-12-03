'use client'

import { ChevronRightIcon, QuoteIcon } from 'lucide-react'
import { CitationBadge } from '@/components/research/chat/citation-badge'
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import type { EvidenceChunk } from '@/lib/types'

export function EvidenceSection({ evidence }: { evidence: EvidenceChunk[] }) {
  if (evidence.length === 0) return null
  return (
    <Collapsible className="rounded-xl border bg-card/50">
      <CollapsibleTrigger className="group/evidence flex w-full items-center gap-2 rounded-xl px-3.5 py-2.5 text-left text-sm font-medium text-muted-foreground transition-colors outline-none hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring/50">
        <QuoteIcon className="size-3.5" aria-hidden="true" />
        Supporting evidence
        <span className="rounded-full bg-muted px-1.5 text-[11px] tabular-nums">{evidence.length}</span>
        <ChevronRightIcon
          className="ml-auto size-4 transition-transform group-data-[panel-open]/evidence:rotate-90"
          aria-hidden="true"
        />
      </CollapsibleTrigger>
      <CollapsibleContent>
        <ol className="flex flex-col gap-2 px-3.5 pb-3.5">
          {evidence.map((chunk, index) => (
            <li key={chunk.id} className="rounded-lg border bg-background p-3">
              <div className="mb-1.5 flex items-center gap-2 text-xs text-muted-foreground">
                <span className="font-mono tabular-nums">#{index + 1}</span>
                {chunk.page !== undefined && <CitationBadge page={chunk.page} snippet={chunk.text} className="mx-0" />}
                {chunk.source && <span className="truncate">{chunk.source}</span>}
                {typeof chunk.score === 'number' && (
                  <span className="ml-auto font-mono tabular-nums">score {chunk.score.toFixed(3)}</span>
                )}
              </div>
              <p className="line-clamp-6 font-serif text-[13.5px] leading-relaxed text-foreground/80">{chunk.text}</p>
            </li>
          ))}
        </ol>
      </CollapsibleContent>
    </Collapsible>
  )
}
