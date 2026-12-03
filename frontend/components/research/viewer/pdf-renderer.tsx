'use client'

import { AlertCircleIcon } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Document, Page, pdfjs } from 'react-pdf'
import 'react-pdf/dist/Page/AnnotationLayer.css'
import 'react-pdf/dist/Page/TextLayer.css'
import { Skeleton } from '@/components/ui/skeleton'

pdfjs.GlobalWorkerOptions.workerSrc = `https://unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`

interface PdfRendererProps {
  fileUrl: string
  page: number
  zoom: number
  onLoad: (pageCount: number) => void
}

export default function PdfRenderer({ fileUrl, page, zoom, onLoad }: PdfRendererProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState<number>()

  useEffect(() => {
    const node = containerRef.current
    if (!node) return
    const observer = new ResizeObserver(([entry]) => {
      setWidth(Math.max(240, Math.floor(entry.contentRect.width)))
    })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])

  return (
    <div ref={containerRef} className="w-full">
      <Document
        file={fileUrl}
        onLoadSuccess={(pdf) => onLoad(pdf.numPages)}
        loading={<PageSkeleton />}
        error={
          <div role="alert" className="flex flex-col items-center gap-2 py-16 text-center text-sm text-muted-foreground">
            <AlertCircleIcon className="size-5 text-destructive" aria-hidden="true" />
            {"This PDF couldn't be displayed."}
          </div>
        }
      >
        {width && (
          <Page
            pageNumber={page}
            width={width * zoom}
            loading={<PageSkeleton />}
            className="overflow-hidden rounded-md bg-white shadow-sm ring-1 ring-border"
          />
        )}
      </Document>
    </div>
  )
}

export function PageSkeleton() {
  return (
    <div className="flex aspect-[1/1.294] w-full flex-col gap-3 rounded-md border bg-card p-8" aria-hidden="true">
      <Skeleton className="h-5 w-3/4" />
      <Skeleton className="h-3 w-1/2" />
      <div className="mt-4 flex flex-col gap-2">
        {Array.from({ length: 12 }).map((_, i) => (
          <Skeleton key={i} className="h-2.5" style={{ width: `${70 + ((i * 37) % 30)}%` }} />
        ))}
      </div>
    </div>
  )
}
