'use client'

import { ArrowUpIcon } from 'lucide-react'
import { useState, type FormEvent, type KeyboardEvent } from 'react'
import { useResearch } from '@/components/providers/research-provider'
import { InputGroup, InputGroupAddon, InputGroupButton, InputGroupText, InputGroupTextarea } from '@/components/ui/input-group'
import { Kbd } from '@/components/ui/kbd'
import { Spinner } from '@/components/ui/spinner'

export function ChatComposer() {
  const { activeDocument, ask, isAnswering, useMock } = useResearch()
  const [value, setValue] = useState('')
  const isReady = activeDocument?.status === 'ready'
  const canSend = isReady && !isAnswering && value.trim().length > 0

  const submit = (event?: FormEvent) => {
    event?.preventDefault()
    if (!canSend) return
    ask(value.trim())
    setValue('')
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.nativeEvent.isComposing || event.keyCode === 229) return
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submit()
    }
  }

  const placeholder = !activeDocument
    ? 'Upload a document to start asking questions'
    : isReady
      ? `Ask a question about ${activeDocument.name}`
      : 'Waiting for the document to finish processing…'

  return (
    <div className="shrink-0 bg-gradient-to-t from-background via-background to-transparent px-4 pt-2 pb-4 sm:px-6">
      <form onSubmit={submit} className="mx-auto w-full max-w-3xl">
        <InputGroup className="rounded-2xl bg-card shadow-sm has-[textarea:focus-visible]:shadow-md">
          <InputGroupTextarea
            value={value}
            onChange={(event) => setValue(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={placeholder}
            aria-label="Ask a question about the document"
            disabled={!isReady}
            rows={1}
            className="max-h-48 min-h-12 px-4 pt-3.5 text-[15px]"
          />
          <InputGroupAddon align="block-end" className="px-3 pb-3">
            <InputGroupText className="hidden gap-1.5 text-xs sm:flex">
              <Kbd>Enter</Kbd> to send · <Kbd>Shift + Enter</Kbd> for a new line
            </InputGroupText>
            <InputGroupButton
              type="submit"
              size="icon-sm"
              variant="default"
              disabled={!canSend}
              aria-label="Send question"
              className="ml-auto rounded-full"
            >
              {isAnswering ? <Spinner /> : <ArrowUpIcon />}
            </InputGroupButton>
          </InputGroupAddon>
        </InputGroup>
        <p className="mt-2 text-center text-[11px] text-muted-foreground">
          {useMock
            ? 'Mock mode — answers are simulated sample data, not real analysis.'
            : 'Answers are generated only from the selected document. Verify important claims against the cited pages.'}
        </p>
      </form>
    </div>
  )
}
