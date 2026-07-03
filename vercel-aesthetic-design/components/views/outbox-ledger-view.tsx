"use client"

import { Fragment, useMemo, useState } from "react"
import { StatusRing } from "@/components/status-ring"
import { outboxEvents, type OutboxStatus } from "@/lib/clearinghouse-data"

const statusTone: Record<OutboxStatus, "green" | "yellow" | "red" | "blue"> = {
  DELIVERED: "green",
  RETRYING: "yellow",
  FAILED: "red",
  STAGED: "blue",
}

export function OutboxLedgerView() {
  const [query, setQuery] = useState("")
  const [openId, setOpenId] = useState<string | null>(null)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return outboxEvents
    return outboxEvents.filter(
      (e) =>
        e.id.toLowerCase().includes(q) ||
        e.status.toLowerCase().includes(q) ||
        e.routing.toLowerCase().includes(q) ||
        e.routine.toLowerCase().includes(q),
    )
  }, [query])

  return (
    <div className="flex flex-col gap-4">
      {/* Filter bar */}
      <div className="flex items-center gap-3">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter by Event ID, Status, or Routing type…"
          className="w-full max-w-md rounded-md border border-border bg-card px-3 py-2 font-mono text-xs text-foreground placeholder:text-muted-foreground focus:border-ring focus:outline-none"
        />
        <span className="font-mono text-[10px] text-muted-foreground">{filtered.length} events</span>
      </div>

      {/* Ledger table */}
      <div className="overflow-x-auto rounded-lg border border-border bg-card">
        <table className="w-full min-w-[720px] border-collapse">
          <thead>
            <tr className="border-b border-border text-left">
              {["Event ID", "Routing Dispatch Routine", "Retry Index", "Timestamp", "Status", "Payload"].map((h) => (
                <th key={h} className="px-4 py-3 font-mono text-[9px] font-semibold uppercase tracking-[0.16em] text-muted-foreground">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.map((e) => (
              <Fragment key={e.id}>
                <tr className="border-b border-border/60 transition-colors hover:bg-secondary/40">
                  <td className="px-4 py-3 font-mono text-xs font-semibold text-foreground">{e.id}</td>
                  <td className="px-4 py-3">
                    <div className="font-mono text-xs text-foreground">{e.routine}</div>
                    <div className="font-mono text-[10px] text-muted-foreground">{e.routing}</div>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs tabular-nums text-muted-foreground">{e.retry}</td>
                  <td className="px-4 py-3 font-mono text-[11px] tabular-nums text-muted-foreground">{e.timestamp}</td>
                  <td className="px-4 py-3">
                    <StatusRing tone={statusTone[e.status]} label={e.status} pulse={e.status === "RETRYING"} />
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => setOpenId(openId === e.id ? null : e.id)}
                      className="rounded-md border border-border px-2 py-1 font-mono text-[10px] uppercase tracking-widest text-muted-foreground transition-colors hover:border-ring hover:text-foreground"
                    >
                      {openId === e.id ? "[ Close ]" : "[ Inspect Object ]"}
                    </button>
                  </td>
                </tr>
                {openId === e.id && (
                  <tr className="bg-background/60">
                    <td colSpan={6} className="px-4 py-3">
                      <pre className="overflow-x-auto rounded-md border border-border bg-background p-3 font-mono text-[11px] leading-relaxed text-muted-foreground">
                        {JSON.stringify(e.payload, null, 2)}
                      </pre>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
