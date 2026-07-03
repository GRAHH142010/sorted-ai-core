"use client"

import { useState } from "react"
import { GlobalHeader, type Tab } from "@/components/global-header"
import { DashboardView } from "@/components/views/dashboard-view"
import { MarketEngineView } from "@/components/views/market-engine-view"
import { ApiGatewaysView } from "@/components/views/api-gateways-view"
import { OutboxLedgerView } from "@/components/views/outbox-ledger-view"
import { DiagnosticsView } from "@/components/views/diagnostics-view"

export default function Page() {
  const [active, setActive] = useState<Tab>("DASHBOARD")

  return (
    <main className="min-h-screen bg-background text-foreground">
      <GlobalHeader active={active} onSelect={setActive} />
      <div className="mx-auto max-w-[1600px] px-4 py-6 md:px-6">
        {active === "DASHBOARD" && <DashboardView />}
        {active === "MARKET ENGINE" && <MarketEngineView />}
        {active === "API GATEWAYS" && <ApiGatewaysView />}
        {active === "OUTBOX LEDGER" && <OutboxLedgerView />}
        {active === "DIAGNOSTICS" && <DiagnosticsView />}
        {active === "REPORTS" && (
          <div className="flex min-h-[60vh] flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border bg-card">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-muted-foreground">
              Reports Module
            </span>
            <span className="font-mono text-[10px] text-muted-foreground/70">
              Settlement exports & audit ledgers — provisioning
            </span>
          </div>
        )}
      </div>
    </main>
  )
}
