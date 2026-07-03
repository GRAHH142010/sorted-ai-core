"use client"

import { BarChart3, CheckCircle2 } from "lucide-react"
import { cn } from "@/lib/utils"

export const TABS = [
  "DASHBOARD",
  "MARKET ENGINE",
  "API GATEWAYS",
  "OUTBOX LEDGER",
  "DIAGNOSTICS",
  "REPORTS",
] as const
export type Tab = (typeof TABS)[number]

export function GlobalHeader({ active, onSelect }: { active: Tab; onSelect: (t: Tab) => void }) {
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/95 backdrop-blur-xl">
      {/* Top row: brand + secure status */}
      <div className="flex items-center justify-between gap-4 px-4 pt-3 md:px-6">
        <div className="flex items-center gap-2.5">
          <BarChart3 className="h-4 w-4 text-signal-blue" strokeWidth={2.5} />
          <span className="font-mono text-[13px] font-semibold tracking-[0.06em] text-foreground">
            SORTED AI <span className="text-muted-foreground">{"//"}</span>{" "}
            <span className="text-muted-foreground">ACTINIDE CLEARINGHOUSE MARKET TERMINAL</span>
          </span>
        </div>
        <div className="flex items-center gap-1.5 font-mono text-[11px] font-medium tracking-wide">
          <span className="text-muted-foreground">SECURE:</span>
          <span className="text-signal-green">OK</span>
          <CheckCircle2 className="h-3.5 w-3.5 text-signal-green" />
        </div>
      </div>

      {/* Bottom row: tabs */}
      <nav className="flex items-center gap-0.5 overflow-x-auto px-2 md:px-4" aria-label="Primary">
        {TABS.map((tab) => {
          const isActive = tab === active
          return (
            <button
              key={tab}
              type="button"
              onClick={() => onSelect(tab)}
              aria-current={isActive ? "page" : undefined}
              className={cn(
                "relative shrink-0 px-3 py-2.5 font-mono text-[11px] font-semibold uppercase tracking-[0.1em] transition-colors",
                isActive ? "text-signal-blue" : "text-muted-foreground hover:text-foreground",
              )}
            >
              {tab}
              <span
                className={cn(
                  "absolute inset-x-2 -bottom-px h-0.5 rounded-full transition-all",
                  isActive ? "bg-signal-blue" : "bg-transparent",
                )}
              />
            </button>
          )
        })}
      </nav>
    </header>
  )
}
