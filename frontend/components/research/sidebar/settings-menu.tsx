'use client'

import { DatabaseIcon, FlaskConicalIcon, MonitorIcon, MoonIcon, Settings2Icon, SunIcon } from 'lucide-react'
import { useTheme } from 'next-themes'
import type { ReactElement, ReactNode } from 'react'
import { useResearch } from '@/components/providers/research-provider'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { API_URL } from '@/lib/config'

export function SettingsMenu({ trigger, children }: { trigger: ReactElement; children?: ReactNode }) {
  const { theme, setTheme } = useTheme()
  const { useMock, setUseMock } = useResearch()

  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={trigger}>{children}</DropdownMenuTrigger>
      <DropdownMenuContent side="top" align="start" className="w-64">
        <DropdownMenuGroup>
          <DropdownMenuLabel>Data source</DropdownMenuLabel>
          <DropdownMenuRadioGroup
            value={useMock ? 'mock' : 'live'}
            onValueChange={(value) => setUseMock(value === 'mock')}
          >
            <DropdownMenuRadioItem value="live">
              <DatabaseIcon />
              <span className="flex min-w-0 flex-col">
                <span>Live backend</span>
                <span className="truncate text-xs text-muted-foreground">{API_URL}</span>
              </span>
            </DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="mock">
              <FlaskConicalIcon />
              <span className="flex flex-col">
                <span>Mock data</span>
                <span className="text-xs text-muted-foreground">Simulated, for UI preview</span>
              </span>
            </DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuGroup>
          <DropdownMenuLabel>Appearance</DropdownMenuLabel>
          <DropdownMenuRadioGroup value={theme ?? 'system'} onValueChange={(value) => setTheme(String(value))}>
            <DropdownMenuRadioItem value="light">
              <SunIcon />
              Light
            </DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="dark">
              <MoonIcon />
              Dark
            </DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="system">
              <MonitorIcon />
              System
            </DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

export function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme()
  const next = resolvedTheme === 'dark' ? 'light' : 'dark'
  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <Button variant="ghost" size="icon-sm" onClick={() => setTheme(next)} aria-label={`Switch to ${next} mode`} />
        }
      >
        <SunIcon className="hidden dark:block" />
        <MoonIcon className="dark:hidden" />
      </TooltipTrigger>
      <TooltipContent>Toggle theme</TooltipContent>
    </Tooltip>
  )
}

export function SettingsButton({ showLabel = true }: { showLabel?: boolean }) {
  return (
    <SettingsMenu
      trigger={
        <Button
          variant="ghost"
          size={showLabel ? 'sm' : 'icon-sm'}
          aria-label="Settings"
          className={showLabel ? 'justify-start' : undefined}
        />
      }
    >
      <Settings2Icon data-icon={showLabel ? 'inline-start' : undefined} />
      {showLabel && 'Settings'}
    </SettingsMenu>
  )
}
