'use client'

import { AlertCircleIcon, FileTextIcon, SearchIcon, Trash2Icon } from 'lucide-react'
import { useState } from 'react'
import { useResearch } from '@/components/providers/research-provider'
import { Button } from '@/components/ui/button'
import { InputGroup, InputGroupAddon, InputGroupInput } from '@/components/ui/input-group'
import { Progress } from '@/components/ui/progress'
import { Spinner } from '@/components/ui/spinner'
import { formatBytes } from '@/lib/format'
import type { ResearchDocument } from '@/lib/types'
import { cn } from '@/lib/utils'

export function DocumentList({ onSelect }: { onSelect?: () => void }) {
  const { documents, activeDocument, selectDocument, removeDocument } = useResearch()
  const [query, setQuery] = useState('')
  const normalisedQuery = query.trim().toLowerCase()
  const filtered = normalisedQuery
    ? documents.filter((doc) => doc.name.toLowerCase().includes(normalisedQuery))
    : documents

  return (
    <section aria-labelledby="library-heading" className="flex flex-col gap-2">
      <div className="flex items-center justify-between px-2">
        <h2 id="library-heading" className="text-xs font-medium text-muted-foreground">
          Library
        </h2>
        <span className="text-xs tabular-nums text-muted-foreground">{documents.length}</span>
      </div>

      {documents.length > 2 && (
        <InputGroup className="h-8 bg-background">
          <InputGroupAddon>
            <SearchIcon aria-hidden="true" />
          </InputGroupAddon>
          <InputGroupInput
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search documents"
            aria-label="Search documents"
          />
        </InputGroup>
      )}

      {documents.length === 0 ? (
        <p className="px-2 py-3 text-xs leading-relaxed text-muted-foreground">
          No documents yet. Upload a paper to start asking questions.
        </p>
      ) : filtered.length === 0 ? (
        <p className="px-2 py-3 text-xs text-muted-foreground">
          {'No documents match "'}
          {query}
          {'".'}
        </p>
      ) : (
        <ul className="flex flex-col gap-0.5">
          {filtered.map((doc) => (
            <DocumentItem
              key={doc.id}
              document={doc}
              active={doc.id === activeDocument?.id}
              onSelect={() => {
                selectDocument(doc.id)
                onSelect?.()
              }}
              onRemove={() => removeDocument(doc.id)}
            />
          ))}
        </ul>
      )}
    </section>
  )
}

function DocumentItem({
  document,
  active,
  onSelect,
  onRemove,
}: {
  document: ResearchDocument
  active: boolean
  onSelect: () => void
  onRemove: () => void
}) {
  return (
    <li className="group/doc relative">
      <button
        type="button"
        onClick={onSelect}
        aria-current={active ? 'true' : undefined}
        className={cn(
          'flex w-full items-start gap-2.5 rounded-lg px-2 py-2 pr-9 text-left transition-colors outline-none',
          'hover:bg-sidebar-accent focus-visible:ring-2 focus-visible:ring-ring/50',
          active && 'bg-sidebar-accent',
        )}
      >
        <span
          className={cn(
            'mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-md border bg-background text-muted-foreground',
            active && 'border-primary/30 text-primary',
          )}
        >
          {document.status === 'error' ? (
            <AlertCircleIcon className="size-3.5 text-destructive" aria-hidden="true" />
          ) : (
            <FileTextIcon className="size-3.5" aria-hidden="true" />
          )}
        </span>
        <span className="flex min-w-0 flex-1 flex-col gap-1">
          <span className="truncate text-sm font-medium text-sidebar-foreground">
            {document.name}
          </span>
          <DocumentStatusLine document={document} />
        </span>
        {active && (
          <span className="absolute top-1/2 left-0 h-5 w-0.5 -translate-y-1/2 rounded-full bg-primary" />
        )}
        {active && <span className="sr-only">(active)</span>}
      </button>
      <Button
        variant="ghost"
        size="icon-xs"
        onClick={onRemove}
        aria-label={`Remove ${document.name}`}
        className="absolute top-2.5 right-1.5 opacity-0 transition-opacity group-hover/doc:opacity-100 focus-visible:opacity-100"
      >
        <Trash2Icon />
      </Button>
    </li>
  )
}

function DocumentStatusLine({ document }: { document: ResearchDocument }) {
  switch (document.status) {
    case 'uploading':
      return (
        <span className="flex items-center gap-2">
          <Progress value={document.progress} className="flex-1" aria-label="Upload progress" />
          <span className="text-[11px] tabular-nums text-muted-foreground">
            {document.progress}%
          </span>
        </span>
      )
    case 'processing':
      return (
        <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <Spinner className="size-3" />
          Processing document…
        </span>
      )
    case 'error':
      return (
        <span className="line-clamp-2 text-xs text-destructive" role="alert">
          {document.error ?? 'Upload failed'}
        </span>
      )
    default:
      return (
        <span className="text-xs text-muted-foreground">
          {formatBytes(document.sizeBytes)}
          {document.pageCount ? ` · ${document.pageCount} pages` : ''}
          {document.isDemo ? ' · Sample' : ''}
        </span>
      )
  }
}
