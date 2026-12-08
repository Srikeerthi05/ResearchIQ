'use client'

import {
  AlertCircleIcon,
  ArrowUpRightIcon,
  FileSearchIcon,
  FilePlus2Icon,
  FlaskConicalIcon,
  LightbulbIcon,
  ScaleIcon,
  ScrollTextIcon,
} from 'lucide-react'
import { useResearch } from '@/components/providers/research-provider'
import { useFilePicker } from '@/components/research/sidebar/upload-dropzone'
import { Button } from '@/components/ui/button'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Progress } from '@/components/ui/progress'
import { Skeleton } from '@/components/ui/skeleton'
import { Spinner } from '@/components/ui/spinner'

const SUGGESTIONS = [
  { label: 'Summarize this research paper.', icon: ScrollTextIcon },
  { label: 'How does the proposed model work?', icon: FlaskConicalIcon },
  { label: 'What are the main results reported in this paper?', icon: LightbulbIcon },
  { label: 'What are the key contributions of this paper?', icon: ScaleIcon }
]

export function WelcomeScreen() {
  const { activeDocument, ask, isAnswering, removeDocument } = useResearch()
  const openFilePicker = useFilePicker()

  if (!activeDocument) {
    return (
      <Empty className="mx-auto max-w-md flex-1 border-0">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <FileSearchIcon />
          </EmptyMedia>
          <EmptyTitle className="font-serif text-2xl font-normal tracking-tight">
            Understand research, not just read it.
          </EmptyTitle>
          <EmptyDescription>
            Upload a PDF to ask questions and get answers grounded in the paper, with page-level citations.
          </EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button onClick={openFilePicker}>
            <FilePlus2Icon data-icon="inline-start" />
            Upload a paper
          </Button>
        </EmptyContent>
      </Empty>
    )
  }

  if (activeDocument.status === 'error') {
    return (
      <Empty className="mx-auto max-w-md flex-1 border-0">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <AlertCircleIcon className="text-destructive" />
          </EmptyMedia>
          <EmptyTitle>{"We couldn't process this document"}</EmptyTitle>
          <EmptyDescription>{activeDocument.error ?? 'The upload failed. Please try again.'}</EmptyDescription>
        </EmptyHeader>
        <EmptyContent className="flex-row justify-center">
          <Button variant="outline" onClick={() => removeDocument(activeDocument.id)}>
            Remove
          </Button>
          <Button onClick={openFilePicker}>Upload again</Button>
        </EmptyContent>
      </Empty>
    )
  }

  const isReady = activeDocument.status === 'ready'

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-1 flex-col justify-center gap-10 px-4 py-10 sm:px-6">
      <header className="riq-fade-up flex flex-col gap-3">
        <p className="text-xs font-medium tracking-wide text-primary uppercase">ResearchIQ</p>
        <h1 className="font-serif text-3xl leading-tight tracking-tight text-balance sm:text-4xl">
          Understand research, not just read it.
        </h1>
        <p className="max-w-lg leading-relaxed text-pretty text-muted-foreground">
          Ask anything about <span className="font-medium text-foreground">{activeDocument.name}</span>. Every answer
          is grounded in the document and linked to the page it came from.
        </p>
      </header>

      {isReady ? (
        <section aria-label="Suggested questions" className="grid gap-2.5 sm:grid-cols-2">
          {SUGGESTIONS.map(({ label, icon: Icon }, index) => (
            <button
              key={label}
              type="button"
              onClick={() => ask(label)}
              disabled={isAnswering}
              style={{ animationDelay: `${80 + index * 50}ms` }}
              className="group riq-fade-up flex items-start gap-3 rounded-xl border bg-card p-4 text-left transition-all outline-none hover:border-primary/30 hover:bg-accent/40 focus-visible:ring-3 focus-visible:ring-ring/40 disabled:opacity-50"
            >
              <Icon className="mt-0.5 size-4 shrink-0 text-muted-foreground transition-colors group-hover:text-primary" aria-hidden="true" />
              <span className="flex-1 text-sm leading-snug">{label}</span>
              <ArrowUpRightIcon
                className="size-3.5 shrink-0 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100"
                aria-hidden="true"
              />
            </button>
          ))}
        </section>
      ) : (
        <ProcessingCard
          status={activeDocument.status === 'uploading' ? 'uploading' : 'processing'}
          progress={activeDocument.progress}
        />
      )}
    </div>
  )
}

function ProcessingCard({ status, progress }: { status: 'uploading' | 'processing'; progress: number }) {
  return (
    <section aria-live="polite" className="flex flex-col gap-4 rounded-xl border bg-card p-5">
      <div className="flex items-center gap-3">
        <Spinner className="text-primary" />
        <div className="flex flex-1 flex-col gap-0.5">
          <p className="text-sm font-medium">{status === 'uploading' ? 'Uploading document' : 'Processing document'}</p>
          <p className="text-xs text-muted-foreground">
            {status === 'uploading'
              ? 'Sending the PDF to the backend…'
              : 'Extracting text, chunking and indexing pages for retrieval…'}
          </p>
        </div>
        {status === 'uploading' && <span className="text-sm tabular-nums text-muted-foreground">{progress}%</span>}
      </div>
      <Progress value={status === 'uploading' ? progress : null} aria-label="Document progress" />
      <div className="grid gap-2.5 sm:grid-cols-2" aria-hidden="true">
        {[0, 1, 2, 3].map((i) => (
          <Skeleton key={i} className="h-14 rounded-xl" />
        ))}
      </div>
    </section>
  )
}
