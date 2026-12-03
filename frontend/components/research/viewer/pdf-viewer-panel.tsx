'use client'

import {
  ChevronLeftIcon,
  ChevronRightIcon,
  FileTextIcon,
  FlaskConicalIcon,
  PanelRightCloseIcon,
  ScanIcon,
  ZoomInIcon,
  ZoomOutIcon,
} from 'lucide-react'
import dynamic from 'next/dynamic'
import { useEffect, useRef, useState } from 'react'
import { useResearch } from '@/components/providers/research-provider'
import { DemoPage } from '@/components/research/viewer/demo-page'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Skeleton } from '@/components/ui/skeleton'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { cn } from '@/lib/utils'

const PdfRenderer = dynamic(() => import('@/components/research/viewer/pdf-renderer'), {
  ssr: false,
  loading: () => <Skeleton className="aspect-[1/1.294] w-full rounded-md" />,
})

const ZOOM_STEPS = [0.6, 0.75, 0.9, 1, 1.15, 1.3, 1.5, 1.75, 2]

export function PdfViewerPanel({ onClose }: { onClose?: () => void }) {
  const { activeDocument, viewer, setViewer, setPageCount } = useResearch()
  const scrollRef = useRef<HTMLDivElement>(null)
  const [flash, setFlash] = useState(false)
  const pageCount = activeDocument?.pageCount
  const [pageInput, setPageInput] = useState(String(viewer.page))

  useEffect(() => setPageInput(String(viewer.page)), [viewer.page])

  useEffect(() => {
    if (viewer.jumpToken === 0) return
    scrollRef.current?.scrollTo({ top: 0, behavior: 'smooth' })
    setFlash(true)
    const timeout = setTimeout(() => setFlash(false), 900)
    return () => clearTimeout(timeout)
  }, [viewer.jumpToken])

  const goTo = (page: number) => {
    const max = pageCount ?? page
    setViewer({ page: Math.min(Math.max(1, page), Math.max(1, max)), highlight: undefined })
  }

  const zoomIndex = ZOOM_STEPS.findIndex((step) => step >= viewer.zoom - 0.001)
  const zoomBy = (direction: 1 | -1) => {
    const next = ZOOM_STEPS[Math.min(Math.max(0, zoomIndex + direction), ZOOM_STEPS.length - 1)]
    setViewer({ zoom: next })
  }

  return (
    <section aria-label="Document viewer" className="flex h-full min-w-0 flex-col bg-muted/40">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b bg-background px-3">
        <FileTextIcon className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
        <p className="min-w-0 flex-1 truncate text-sm font-medium">{activeDocument?.name ?? 'Document'}</p>
        {activeDocument?.isDemo && (
          <Badge variant="outline" className="shrink-0 gap-1 text-muted-foreground">
            <FlaskConicalIcon data-icon="inline-start" />
            Sample
          </Badge>
        )}
        {onClose && (
          <ToolbarButton label="Hide document viewer" onClick={onClose}>
            <PanelRightCloseIcon />
          </ToolbarButton>
        )}
      </header>

      {activeDocument && (
        <div className="flex h-11 shrink-0 items-center justify-between gap-2 border-b bg-background px-2">
          <div className="flex items-center gap-0.5">
            <ToolbarButton label="Previous page" onClick={() => goTo(viewer.page - 1)} disabled={viewer.page <= 1}>
              <ChevronLeftIcon />
            </ToolbarButton>
            <form
              onSubmit={(event) => {
                event.preventDefault()
                const parsed = Number(pageInput)
                if (Number.isFinite(parsed)) goTo(parsed)
                else setPageInput(String(viewer.page))
              }}
              className="flex items-center gap-1.5 text-xs text-muted-foreground"
            >
              <label htmlFor="riq-page-input" className="sr-only">
                Page number
              </label>
              <input
                id="riq-page-input"
                inputMode="numeric"
                value={pageInput}
                onChange={(event) => setPageInput(event.target.value.replace(/\D/g, ''))}
                onBlur={() => setPageInput(String(viewer.page))}
                className="h-7 w-10 rounded-md border bg-background text-center text-xs text-foreground tabular-nums outline-none focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/40"
              />
              <span className="tabular-nums">/ {pageCount ?? '–'}</span>
            </form>
            <ToolbarButton
              label="Next page"
              onClick={() => goTo(viewer.page + 1)}
              disabled={pageCount !== undefined && viewer.page >= pageCount}
            >
              <ChevronRightIcon />
            </ToolbarButton>
          </div>

          <div className="flex items-center gap-0.5">
            <ToolbarButton label="Zoom out" onClick={() => zoomBy(-1)} disabled={zoomIndex <= 0}>
              <ZoomOutIcon />
            </ToolbarButton>
            <button
              type="button"
              onClick={() => setViewer({ zoom: 1 })}
              className="h-7 w-12 rounded-md text-xs text-muted-foreground tabular-nums transition-colors hover:bg-muted hover:text-foreground"
              aria-label="Reset zoom to 100%"
            >
              {Math.round(viewer.zoom * 100)}%
            </button>
            <ToolbarButton
              label="Zoom in"
              onClick={() => zoomBy(1)}
              disabled={zoomIndex >= ZOOM_STEPS.length - 1}
            >
              <ZoomInIcon />
            </ToolbarButton>
            <ToolbarButton label="Fit width" onClick={() => setViewer({ zoom: 1 })}>
              <ScanIcon />
            </ToolbarButton>
          </div>
        </div>
      )}

      <div ref={scrollRef} className="min-h-0 flex-1 overflow-auto p-4 sm:p-6">
        {!activeDocument ? (
          <Empty className="h-full border-0">
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <FileTextIcon />
              </EmptyMedia>
              <EmptyTitle>No document open</EmptyTitle>
              <EmptyDescription>Upload or select a paper to preview it here.</EmptyDescription>
            </EmptyHeader>
          </Empty>
        ) : (
          <div
            key={`${activeDocument.id}-${viewer.page}`}
            className={cn('riq-fade-up mx-auto rounded-md', flash && 'riq-flash')}
            style={{ width: `${Math.max(100, viewer.zoom * 100)}%`, maxWidth: viewer.zoom > 1 ? 'none' : undefined }}
          >
            {activeDocument.isDemo ? (
              <DemoPage page={viewer.page} zoom={viewer.zoom} highlight={viewer.highlight} />
            ) : activeDocument.fileUrl ? (
              <PdfRenderer
                fileUrl={activeDocument.fileUrl}
                page={viewer.page}
                zoom={1}
                onLoad={(count) => setPageCount(activeDocument.id, count)}
              />
            ) : (
              <Skeleton className="aspect-[1/1.294] w-full rounded-md" />
            )}
          </div>
        )}
      </div>
    </section>
  )
}

function ToolbarButton({
  label,
  children,
  onClick,
  disabled,
}: {
  label: string
  children: React.ReactNode
  onClick: () => void
  disabled?: boolean
}) {
  return (
    <Tooltip>
      <TooltipTrigger
        render={<Button variant="ghost" size="icon-sm" onClick={onClick} disabled={disabled} aria-label={label} />}
      >
        {children}
      </TooltipTrigger>
      <TooltipContent>{label}</TooltipContent>
    </Tooltip>
  )
}
