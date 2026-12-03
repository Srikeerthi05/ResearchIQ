'use client'

import { useResearch } from '@/components/providers/research-provider'
import { ChatComposer } from '@/components/research/chat/chat-composer'
import { ChatHeader } from '@/components/research/chat/chat-header'
import { MessageList } from '@/components/research/chat/message-list'
import { WelcomeScreen } from '@/components/research/chat/welcome-screen'

interface ChatWorkspaceProps {
  onOpenSidebar: () => void
  onTogglePdf: () => void
  pdfOpen: boolean
}

export function ChatWorkspace(props: ChatWorkspaceProps) {
  const { activeConversation } = useResearch()
  const messages = activeConversation?.messages ?? []

  return (
    <main className="flex min-w-0 flex-1 flex-col bg-background">
      <ChatHeader {...props} />
      <div className="flex min-h-0 flex-1 flex-col">
        {messages.length > 0 ? (
          <MessageList messages={messages} />
        ) : (
          <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
            <WelcomeScreen />
          </div>
        )}
      </div>
      <ChatComposer />
    </main>
  )
}
