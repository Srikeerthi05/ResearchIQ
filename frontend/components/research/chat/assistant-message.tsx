'use client'

import { AlertTriangleIcon, CheckIcon, CopyIcon, FlaskConicalIcon, RefreshCwIcon, SearchXIcon } from 'lucide-react'
import { useState } from 'react'
import { useResearch } from '@/components/providers/research-provider'
import { LogoMark } from '@/components/research/brand/logo'
import { CitationBadge } from '@/components/research/chat/citation-badge'
import { EvidenceSection } from '@/components/research/chat/evidence-section'
import { MarkdownAnswer } from '@/components/research/chat/markdown-answer'
import { ThinkingIndicator } from '@/components/research/chat/thinking-indicator'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import type { AssistantMessage as AssistantMessageType } from '@/lib/types'

export function AssistantMessage({ message, isLatest }: { message: AssistantMessageType; isLatest: boolean }) {
  const { regenerate, isAnswering } = useResearch()

  return (
    <article aria-label="ResearchIQ answer" className="riq-fade-up flex gap-3.5">
      <LogoMark className="mt-0.5 size-6 rounded-md" />
      <div className="flex min-w-0 flex-1 flex-col gap-3.5">
        {message.status === 'pending' && <ThinkingIndicator />}

        {message.status === 'error' && (
          <Alert variant="destructive">
            <AlertTriangleIcon />
            <AlertTitle>{"Couldn't get an answer"}</AlertTitle>
            <AlertDescription>
              <p>{message.error ?? 'Something went wrong while contacting the backend.'}</p>
              <Button
                variant="outline"
                size="sm"
                className="mt-2"
                onClick={() => regenerate(message.id)}
                disabled={isAnswering}
              >
                <RefreshCwIcon data-icon="inline-start" />
                Try again
              </Button>
            </AlertDescription>
          </Alert>
        )}

        {message.status === 'done' && message.result && (
          <>
            {message.result.origin === 'mock' && (
              <Badge variant="outline" className="w-fit gap-1 text-muted-foreground">
                <FlaskConicalIcon data-icon="inline-start" />
                Sample response · mock data
              </Badge>
            )}

            {message.result.notFound ? (
              <NotFoundNotice answer={message.result.answer} />
            ) : (
              <MarkdownAnswer content={message.result.answer} />
            )}

            {message.result.citations.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="mr-1 text-xs font-medium text-muted-foreground">Sources</span>
                {message.result.citations.map((citation) => (
                  <CitationBadge key={citation.page} page={citation.page} snippet={citation.snippet} className="mx-0" />
                ))}
              </div>
            )}

            <EvidenceSection evidence={message.result.evidence} />

            <MessageActions
              text={message.result.answer}
              onRegenerate={() => regenerate(message.id)}
              disabled={isAnswering}
              retrievalMethod={message.result.retrievalMethod}
              emphasise={isLatest}
            />
          </>
        )}
      </div>
    </article>
  )
}

function NotFoundNotice({ answer }: { answer: string }) {
  return (
    <div className="flex flex-col gap-3 rounded-xl border border-dashed bg-muted/30 p-4">
      <div className="flex items-center gap-2.5">
        <span className="flex size-8 items-center justify-center rounded-lg bg-background text-muted-foreground ring-1 ring-border">
          <SearchXIcon className="size-4" aria-hidden="true" />
        </span>
        <div>
          <p className="text-sm font-medium">Not found in this document</p>
          <p className="text-xs text-muted-foreground">
            {"ResearchIQ only answers from the paper's text, so it won't guess."}
          </p>
        </div>
      </div>
      {answer && <p className="text-sm leading-relaxed text-muted-foreground">{answer}</p>}
      <ul className="flex list-disc flex-col gap-1 pl-5 text-xs text-muted-foreground">
        <li>Try rephrasing with terms the authors use.</li>
        <li>Ask about a specific section, table or figure.</li>
        <li>Check that the right document is selected.</li>
      </ul>
    </div>
  )
}

function MessageActions({
  text,
  onRegenerate,
  disabled,
  retrievalMethod,
  emphasise,
}: {
  text: string
  onRegenerate: () => void
  disabled: boolean
  retrievalMethod?: string
  emphasise: boolean
}) {
  const [copied, setCopied] = useState(false)

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 1600)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div
      className={
        emphasise
          ? 'flex items-center gap-1'
          : 'flex items-center gap-1 opacity-60 transition-opacity hover:opacity-100 focus-within:opacity-100'
      }
    >
      <Tooltip>
        <TooltipTrigger
          render={<Button variant="ghost" size="icon-sm" onClick={copy} aria-label={copied ? 'Copied' : 'Copy answer'} />}
        >
          {copied ? <CheckIcon /> : <CopyIcon />}
        </TooltipTrigger>
        <TooltipContent>{copied ? 'Copied' : 'Copy answer'}</TooltipContent>
      </Tooltip>
      <Tooltip>
        <TooltipTrigger
          render={
            <Button variant="ghost" size="icon-sm" onClick={onRegenerate} disabled={disabled} aria-label="Regenerate answer" />
          }
        >
          <RefreshCwIcon />
        </TooltipTrigger>
        <TooltipContent>Regenerate</TooltipContent>
      </Tooltip>
      {retrievalMethod && (
        <span className="ml-2 font-mono text-[11px] text-muted-foreground">retrieval: {retrievalMethod}</span>
      )}
      <span className="sr-only" aria-live="polite">
        {copied ? 'Answer copied to clipboard' : ''}
      </span>
    </div>
  )
}
