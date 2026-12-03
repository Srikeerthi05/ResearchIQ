import { ResearchProvider } from '@/components/providers/research-provider'
import { AppShell } from '@/components/research/app-shell'

export default function Page() {
  return (
    <ResearchProvider>
      <AppShell />
    </ResearchProvider>
  )
}
