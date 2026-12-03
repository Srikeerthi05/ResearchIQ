import { Skeleton } from '@/components/ui/skeleton'

export function ThinkingIndicator() {
  return (
    <div role="status" aria-live="polite" className="flex flex-col gap-3">
      <div className="flex items-center gap-2.5 text-sm text-muted-foreground">
        <span className="flex items-center gap-1" aria-hidden="true">
          <span className="size-1.5 animate-[riq-bounce_1.2s_ease-in-out_infinite] rounded-full bg-primary" />
          <span className="size-1.5 animate-[riq-bounce_1.2s_ease-in-out_0.15s_infinite] rounded-full bg-primary/70" />
          <span className="size-1.5 animate-[riq-bounce_1.2s_ease-in-out_0.3s_infinite] rounded-full bg-primary/40" />
        </span>
        <span className="riq-shimmer-text">Analyzing your document...</span>
      </div>
      <div className="flex flex-col gap-2" aria-hidden="true">
        <Skeleton className="h-3.5 w-[92%]" />
        <Skeleton className="h-3.5 w-[78%]" />
        <Skeleton className="h-3.5 w-[64%]" />
      </div>
    </div>
  )
}
