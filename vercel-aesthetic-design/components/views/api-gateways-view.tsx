"use client"

import { useState } from "react"
import { StatusRing } from "@/components/status-ring"
import { cn } from "@/lib/utils"
import { gateways as initialGateways, type Gateway } from "@/lib/clearinghouse-data"

export function ApiGatewaysView() {
  const [gateways, setGateways] = useState<Gateway[]>(initialGateways)

  const toggle = (id: string) => {
    setGateways((prev) =>
      prev.map((g) =>
        g.id === id ? { ...g, status: g.status === "ACTIVE" ? "REVOKED" : "ACTIVE" } : g,
      ),
    )
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="font-mono text-[11px] uppercase tracking-[0.18em] text-muted-foreground">
          Credential Registry — FactoryBiddingGateway
        </h2>
        <span className="font-mono text-[10px] text-muted-foreground">
          {gateways.filter((g) => g.status === "ACTIVE").length} active / {gateways.length} endpoints
        </span>
      </div>

      <div className="grid gap-3">
        {gateways.map((g) => {
          const revoked = g.status === "REVOKED"
          return (
            <div
              key={g.id}
              className={cn(
                "grid gap-4 rounded-lg border border-border bg-card p-4 transition-opacity md:grid-cols-[1.4fr_1fr_auto] md:items-center",
                revoked && "opacity-40",
              )}
            >
              {/* Left: identity */}
              <div className="flex flex-col gap-1.5">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-semibold text-foreground">{g.name}</span>
                  <StatusRing tone={revoked ? "red" : "green"} label={g.status} />
                </div>
                <span className="font-mono text-[11px] text-muted-foreground">{g.url}</span>
                <span className="font-mono text-[11px] tracking-wider text-muted-foreground">{g.keyMask}</span>
              </div>

              {/* Center: economics */}
              <div className="flex gap-6">
                <div className="flex flex-col gap-0.5">
                  <span className="font-mono text-[9px] uppercase tracking-[0.16em] text-muted-foreground">Multiplier</span>
                  <span className="font-mono text-sm tabular-nums text-foreground">{g.multiplier.toFixed(2)}x</span>
                </div>
                <div className="flex flex-col gap-0.5">
                  <span className="font-mono text-[9px] uppercase tracking-[0.16em] text-muted-foreground">Slippage</span>
                  <span className="font-mono text-sm tabular-nums text-foreground">{g.slippage.toFixed(2)}%</span>
                </div>
              </div>

              {/* Right: actions */}
              <div className="flex justify-start md:justify-end">
                <button
                  type="button"
                  onClick={() => toggle(g.id)}
                  className={cn(
                    "rounded-md border px-3 py-1.5 font-mono text-[10px] font-bold uppercase tracking-widest transition-colors",
                    revoked
                      ? "border-signal-green/40 text-signal-green hover:bg-signal-green/10"
                      : "border-signal-red/40 text-signal-red hover:bg-signal-red/10",
                  )}
                >
                  {revoked ? "[ Restore Access Key ]" : "[ Revoke Access Key ]"}
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
