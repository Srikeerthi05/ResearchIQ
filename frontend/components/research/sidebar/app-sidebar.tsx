'use client'

import { FilePlus2Icon, MessageSquarePlusIcon, PanelLeftCloseIcon, PanelLeftOpenIcon } from 'lucide-react'
import { useResearch } from '@/components/providers/research-provider'
import { Logo, LogoMark } from '@/components/research/brand/logo'
import { ChatHistory } from '@/components/research/sidebar/chat-history'
import { DocumentList } from '@/components/research/sidebar/document-list'
import { SettingsButton, ThemeToggle } from '@/components/research/sidebar/settings-menu'
import { UploadDropzone, useFilePicker } from '@/components/research/sidebar/upload-dropzone'
import { Button } from '@/components/ui/button'
import { DEMO_MODE } from '@/lib/config'
import { Separator } from '@/components/ui/separator'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'

interface AppSidebarProps {
  collapsed?: boolean
  onToggleCollapsed?: () => void
  /** Called after navigation, used to close the mobile drawer. */
  onNavigate?: () => void
}

export function AppSidebar({ collapsed = false, onToggleCollapsed, onNavigate }: AppSidebarProps) {
  const { startNewChat, activeDocument } = useResearch()
  const openFilePicker = useFilePicker()

  if (collapsed) {
    return (
      <nav aria-label="Sidebar" className="flex h-full w-full flex-col items-center gap-2 py-3">
        <LogoMark />
        <Separator className="my-1 w-8" />
        <RailButton label="Expand sidebar" onClick={onToggleCollapsed}>
          <PanelLeftOpenIcon />
        </RailButton>
        {!DEMO_MODE && (
        <RailButton label="Upload document" onClick={openFilePicker}>
          <FilePlus2Icon />
        </RailButton>
        )}
        <RailButton label="New chat" onClick={startNewChat} disabled={!activeDocument}>
          <MessageSquarePlusIcon />
        </RailButton>
        <div className="mt-auto flex flex-col items-center gap-1">
          <ThemeToggle />
          <SettingsButton showLabel={false} />
        </div>
      </nav>
    )
  }

  return (
    <nav aria-label="Sidebar" className="flex h-full w-full min-w-0 flex-col">
      <div className="flex h-14 shrink-0 items-center justify-between px-4">
        <Logo />
        {onToggleCollapsed && (
          <Tooltip>
            <TooltipTrigger
              render={<Button variant="ghost" size="icon-sm" onClick={onToggleCollapsed} aria-label="Collapse sidebar" />}
            >
              <PanelLeftCloseIcon />
            </TooltipTrigger>
            <TooltipContent side="right">Collapse sidebar</TooltipContent>
          </Tooltip>
        )}
      </div>

      <div className="flex shrink-0 flex-col gap-2 px-3 pb-3">
        {!DEMO_MODE && (
        <Button onClick={openFilePicker} className="w-full justify-start">
          <FilePlus2Icon data-icon="inline-start" />
          New document
        </Button>
        )}
        <Button
          variant="outline"
          onClick={() => {
            startNewChat()
            onNavigate?.()
          }}
          disabled={!activeDocument}
          className="w-full justify-start"
        >
          <MessageSquarePlusIcon data-icon="inline-start" />
          New chat
        </Button>
      </div>

      <div className="flex min-h-0 flex-1 flex-col gap-5 overflow-y-auto px-3 pb-4 scrollbar-thin">
        {!DEMO_MODE && <UploadDropzone />}
        <DocumentList onSelect={onNavigate} />
        <ChatHistory onSelect={onNavigate} />
      </div>

      <div className="flex shrink-0 items-center justify-between border-t border-sidebar-border px-3 py-2">
        <SettingsButton />
        <ThemeToggle />
      </div>
    </nav>
  )
}

function RailButton({
  label,
  children,
  onClick,
  disabled,
}: {
  label: string
  children: React.ReactNode
  onClick?: () => void
  disabled?: boolean
}) {
  return (
    <Tooltip>
      <TooltipTrigger
        render={<Button variant="ghost" size="icon" onClick={onClick} disabled={disabled} aria-label={label} />}
      >
        {children}
      </TooltipTrigger>
      <TooltipContent side="right">{label}</TooltipContent>
    </Tooltip>
  )
}
