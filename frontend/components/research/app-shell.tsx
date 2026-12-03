'use client'

import { useEffect, useState } from 'react'
import { useResearch } from '@/components/providers/research-provider'
import { ChatWorkspace } from '@/components/research/chat/chat-workspace'
import { AppSidebar } from '@/components/research/sidebar/app-sidebar'
import { PdfViewerPanel } from '@/components/research/viewer/pdf-viewer-panel'
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet'
import { useMediaQuery } from '@/hooks/use-media-query'
import { cn } from '@/lib/utils'

export function AppShell() {
  const { pdfPanelOpen, setPdfPanelOpen, viewer, activeDocument } = useResearch()
  const isDesktop = useMediaQuery('(min-width: 1024px)')
  const [collapsed, setCollapsed] = useState(false)
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)
  const [mobilePdfOpen, setMobilePdfOpen] = useState(false)

  useEffect(() => {
    if (viewer.jumpToken > 0 && !isDesktop) setMobilePdfOpen(true)
  }, [viewer.jumpToken, isDesktop])

  const showDesktopPdf = isDesktop && pdfPanelOpen && Boolean(activeDocument)

  return (
    <div className="flex h-dvh w-full overflow-hidden bg-background">
      <aside
        className={cn(
          'hidden shrink-0 border-r border-sidebar-border bg-sidebar text-sidebar-foreground transition-[width] duration-300 ease-out md:flex',
          collapsed ? 'w-[60px]' : 'w-[284px]',
        )}
      >
        <AppSidebar collapsed={collapsed} onToggleCollapsed={() => setCollapsed((value) => !value)} />
      </aside>

      <Sheet open={mobileSidebarOpen} onOpenChange={setMobileSidebarOpen}>
        <SheetContent side="left" className="w-[88vw] max-w-[320px] bg-sidebar p-0" showCloseButton={false}>
          <SheetTitle className="sr-only">Navigation</SheetTitle>
          <AppSidebar onNavigate={() => setMobileSidebarOpen(false)} />
        </SheetContent>
      </Sheet>

      <ChatWorkspace
        onOpenSidebar={() => setMobileSidebarOpen(true)}
        pdfOpen={isDesktop ? pdfPanelOpen : mobilePdfOpen}
        onTogglePdf={() => (isDesktop ? setPdfPanelOpen(!pdfPanelOpen) : setMobilePdfOpen((value) => !value))}
      />

      <aside
        aria-hidden={!showDesktopPdf}
        inert={!showDesktopPdf}
        className={cn(
          'hidden shrink-0 overflow-hidden border-l transition-[width,opacity] duration-300 ease-out lg:block',
          showDesktopPdf ? 'w-[min(46vw,640px)] opacity-100' : 'w-0 border-l-0 opacity-0',
        )}
      >
        <div className="h-full w-full min-w-[360px]">
          {isDesktop && <PdfViewerPanel onClose={() => setPdfPanelOpen(false)} />}
        </div>
      </aside>

      {!isDesktop && (
        <Sheet open={mobilePdfOpen} onOpenChange={setMobilePdfOpen}>
          <SheetContent side="right" className="w-full max-w-full p-0 sm:max-w-xl" showCloseButton={false}>
            <SheetTitle className="sr-only">Document viewer</SheetTitle>
            <PdfViewerPanel onClose={() => setMobilePdfOpen(false)} />
          </SheetContent>
        </Sheet>
      )}
    </div>
  )
}
