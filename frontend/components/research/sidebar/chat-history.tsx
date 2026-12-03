'use client'

import { MessageSquareTextIcon, XIcon } from 'lucide-react'
import { useResearch } from '@/components/providers/research-provider'
import { Button } from '@/components/ui/button'
import { formatRelativeTime } from '@/lib/format'
import { cn } from '@/lib/utils'

export function ChatHistory({ onSelect }: { onSelect?: () => void }) {
  const { conversations, documents, activeConversation, selectConversation, deleteConversation } =
    useResearch()

  return (
    <section aria-labelledby="history-heading" className="flex flex-col gap-2">
      <h2 id="history-heading" className="px-2 text-xs font-medium text-muted-foreground">
        Recent chats
      </h2>
      {conversations.length === 0 ? (
        <p className="px-2 py-1 text-xs text-muted-foreground">Your conversations will appear here.</p>
      ) : (
        <ul className="flex flex-col gap-0.5">
          {conversations.map((conversation) => {
            const doc = documents.find((d) => d.id === conversation.documentId)
            const active = conversation.id === activeConversation?.id
            return (
              <li key={conversation.id} className="group/chat relative">
                <button
                  type="button"
                  onClick={() => {
                    selectConversation(conversation.id)
                    onSelect?.()
                  }}
                  aria-current={active ? 'true' : undefined}
                  className={cn(
                    'flex w-full items-start gap-2.5 rounded-lg px-2 py-1.5 pr-8 text-left transition-colors outline-none',
                    'hover:bg-sidebar-accent focus-visible:ring-2 focus-visible:ring-ring/50',
                    active && 'bg-sidebar-accent',
                  )}
                >
                  <MessageSquareTextIcon
                    className={cn('mt-0.5 size-3.5 shrink-0 text-muted-foreground', active && 'text-primary')}
                    aria-hidden="true"
                  />
                  <span className="flex min-w-0 flex-col">
                    <span className="truncate text-sm text-sidebar-foreground">{conversation.title}</span>
                    <span className="truncate text-[11px] text-muted-foreground">
                      {formatRelativeTime(conversation.updatedAt)}
                      {doc ? ` · ${doc.name}` : ''}
                    </span>
                  </span>
                </button>
                <Button
                  variant="ghost"
                  size="icon-xs"
                  aria-label={`Delete chat ${conversation.title}`}
                  onClick={() => deleteConversation(conversation.id)}
                  className="absolute top-1.5 right-1 opacity-0 transition-opacity group-hover/chat:opacity-100 focus-visible:opacity-100"
                >
                  <XIcon />
                </Button>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
