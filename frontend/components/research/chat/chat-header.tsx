'use client'

import { BookOpenIcon, FlaskConicalIcon, MenuIcon, PanelRightCloseIcon, PanelRightOpenIcon, RadioIcon } from 'lucide-react'
import { useResearch } from '@/components/providers/research-provider'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'

interface ChatHeaderProps {
  onOpenSidebar: () => void
  onTogglePdf: () => void
  pdfOpen: boolean
}

export function ChatHeader({ onOpenSidebar, onTogglePdf, pdfOpen }: ChatHeaderProps) {
  const { activeDocument, activeConversation, useMock } = useResearch()

  return (
    <header className="flex h-14 shrink-0 items-center gap-2 border-b px-3 sm:px-4">
      <Button variant="ghost" size="icon-sm" className="md:hidden" onClick={onOpenSidebar} aria-label="Open sidebar">
        <MenuIcon />
      </Button>

      <div className="flex min-w-0 flex-1 flex-col">
        <p className="truncate text-sm font-medium">
          {activeConversation?.title ?? activeDocument?.name ?? 'No document selected'}
        </p>
        {activeConversation && activeDocument && (
          <p className="truncate text-xs text-muted-foreground">{activeDocument.name}</p>
        )}
      </div>

      <Badge variant={useMock ? 'outline' : 'secondary'} className="shrink-0 gap-1">
        {useMock ? <FlaskConicalIcon data-icon="inline-start" /> : <RadioIcon data-icon="inline-start" />}
        {useMock ? 'Mock' : 'Live'}
      </Badge>

      <Tooltip>
        <TooltipTrigger
          render={
            <Button
              variant="ghost"
              size="icon-sm"
              onClick={onTogglePdf}
              disabled={!activeDocument}
              aria-label={pdfOpen ? 'Hide document viewer' : 'Show document viewer'}
              aria-pressed={pdfOpen}
            />
          }
        >
          <span className="hidden lg:contents">{pdfOpen ? <PanelRightCloseIcon /> : <PanelRightOpenIcon />}</span>
          <span className="contents lg:hidden">
            <BookOpenIcon />
          </span>
        </TooltipTrigger>
        <TooltipContent>{pdfOpen ? 'Hide document' : 'Show document'}</TooltipContent>
      </Tooltip>
    </header>
  )
}
