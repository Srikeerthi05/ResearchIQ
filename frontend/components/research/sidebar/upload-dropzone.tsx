'use client'

import { UploadIcon } from 'lucide-react'
import { useId, useRef, useState, type DragEvent } from 'react'
import { useResearch } from '@/components/providers/research-provider'
import { cn } from '@/lib/utils'

export function UploadDropzone({ className }: { className?: string }) {
  const { uploadFiles } = useResearch()
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [isDragging, setIsDragging] = useState(false)
  const dragDepth = useRef(0)

  const handleDrop = (event: DragEvent) => {
    event.preventDefault()
    dragDepth.current = 0
    setIsDragging(false)
    if (event.dataTransfer.files.length) uploadFiles(event.dataTransfer.files)
  }

  return (
    <label
      htmlFor={inputId}
      onDragEnter={(event) => {
        event.preventDefault()
        dragDepth.current += 1
        setIsDragging(true)
      }}
      onDragOver={(event) => event.preventDefault()}
      onDragLeave={() => {
        dragDepth.current -= 1
        if (dragDepth.current <= 0) setIsDragging(false)
      }}
      onDrop={handleDrop}
      className={cn(
        'group flex cursor-pointer flex-col items-center gap-1.5 rounded-xl border border-dashed border-sidebar-border px-4 py-5 text-center transition-colors',
        'hover:border-primary/40 hover:bg-sidebar-accent/60 has-focus-visible:border-ring has-focus-visible:ring-3 has-focus-visible:ring-ring/40',
        isDragging && 'border-primary bg-accent',
        className,
      )}
    >
      <span
        className={cn(
          'flex size-8 items-center justify-center rounded-lg border bg-background text-muted-foreground transition-colors group-hover:text-primary',
          isDragging && 'border-primary/40 text-primary',
        )}
      >
        <UploadIcon className="size-4" aria-hidden="true" />
      </span>
      <span className="text-sm font-medium text-sidebar-foreground">
        {isDragging ? 'Drop to upload' : 'Drop a PDF here'}
      </span>
      <span className="text-xs text-muted-foreground">or click to browse · up to 50 MB</span>
      <input
        ref={inputRef}
        id={inputId}
        type="file"
        accept="application/pdf,.pdf"
        multiple
        className="sr-only"
        onChange={(event) => {
          if (event.target.files?.length) uploadFiles(event.target.files)
          event.target.value = ''
        }}
      />
    </label>
  )
}

/** Hidden file input + trigger used by compact "New document" buttons. */
export function useFilePicker() {
  const { uploadFiles } = useResearch()
  const open = () => {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = 'application/pdf,.pdf'
    input.multiple = true
    input.onchange = () => {
      if (input.files?.length) uploadFiles(input.files)
    }
    input.click()
  }
  return open
}
