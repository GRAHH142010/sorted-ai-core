"use client"

import { useEffect, useState } from "react"
import {
  Antenna,
  BrainCircuit,
  Crosshair,
  Database,
  ShieldCheck,
  Check,
  ChevronDown,
  CheckCircle2,
  Clock,
  Sparkles,
} from "lucide-react"
import { cn } from "@/lib/utils"

/* ------------------------------------------------------------------ */
/* Shared numbered panel                                               */
/* ------------------------------------------------------------------ */
function SectionPanel({
  index,
  title,
  right,
  children,
  className,
}: {
  index: string
  title: string
  right?: React.ReactNode
  children: React.ReactNode
  className?: string
}) {
  return (
    <section className={cn("flex flex-col rounded-lg border border-border bg-card", className)}>
      <div className="flex items-center justify-between gap-2 border-b border-border px-4 py-3">
        <h2 className="text-[13px] font-semibold tracking-tight text-foreground">
          <span className="text-muted-foreground">{index}.</span> {title}
        </h2>
        {right}
      </div>
      <div className="flex-1 p-4">{children}</div>
    </section>
  )
}

function SubLabel({ children, live }: { children: React.ReactNode; live?: boolean }) {
  return (
    <div className="mb-2.5 flex items-center justify-between">
      <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-muted-foreground">
        {children}
      </span>
      {live && (
        <span className="inline-flex items-center gap-1.5 font-mono text-[10px] text-signal-green">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-signal-green shadow-[0_0_8px] shadow-signal-green" />
          Live view
        </span>
      )}
    </div>
  )
}

function Badge({
  tone,
  icon,
  children,
}: {
  tone: "green" | "blue"
  icon?: React.ReactNode
  children: React.ReactNode
}) {
  const map = {
    green: "border-signal-green/30 bg-signal-green/5 text-muted-foreground",
    blue: "border-signal-blue/30 bg-signal-blue/5 text-muted-foreground",
  }
  const iconTone = tone === "green" ? "text-signal-green" : "text-signal-blue"
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-[10px] uppercase tracking-wide",
        map[tone],
      )}
    >
      {icon && <span className={iconTone}>{icon}</span>}
      {children}
    </span>
  )
}

/* ------------------------------------------------------------------ */
/* Left column pieces                                                  */
/* ------------------------------------------------------------------ */
function MetricCard({ label, value, tone }: { label: string; value: string; tone: "green" | "amber" }) {
  const map = {
    green: "border-signal-green/25 bg-signal-green/5 text-signal-green",
    amber: "border-signal-yellow/25 bg-signal-yellow/5 text-signal-yellow",
  }
  return (
    <div className={cn("flex flex-col gap-1.5 rounded-md border p-3", map[tone])}>
      <span className="font-mono text-[9px] font-semibold uppercase leading-tight tracking-[0.1em] text-muted-foreground">
        {label}
      </span>
      <span className="font-mono text-2xl font-semibold tabular-nums">{value}</span>
    </div>
  )
}

const MATRIX_COLS = ["Purity", "Color", "Grade", "Contam", "Mass", "Match"]
const MATRIX_ROWS = [
  { id: "BALE_#4091", cells: [true, true, true, true, true, true] },
  { id: "BALE_#4092", cells: [false, true, true, false, true, false] },
  { id: "BALE_#4093", cells: [false, true, false, true, false, false] },
  { id: "BALE_#4094", cells: [false, true, true, false, true, false] },
  { id: "BALE_#4095", cells: [true, false, true, false, true, true] },
  { id: "BALE_#4096", cells: [false, true, false, true, false, false] },
]

function SpecMatchingMatrix() {
  return (
    <div className="overflow-hidden rounded-md border border-border">
      <table className="w-full border-collapse text-left">
        <thead>
          <tr className="bg-secondary/60">
            <th className="px-2.5 py-2 font-mono text-[9px] font-semibold uppercase tracking-wide text-muted-foreground">
              Inbound ID
            </th>
            {MATRIX_COLS.map((c) => (
              <th
                key={c}
                className="px-1 py-2 text-center font-mono text-[9px] font-semibold uppercase tracking-wide text-muted-foreground"
              >
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {MATRIX_ROWS.map((row) => (
            <tr key={row.id} className="border-t border-border">
              <td className="px-2.5 py-1.5 font-mono text-[10px] text-foreground">{row.id}</td>
              {row.cells.map((on, i) => (
                <td key={i} className="px-1 py-1.5 text-center">
                  <span
                    className={cn(
                      "mx-auto flex h-4 w-4 items-center justify-center rounded-[3px]",
                      on ? "bg-signal-green/20" : "bg-transparent",
                    )}
                  >
                    {on && <Check className="h-3 w-3 text-signal-green" strokeWidth={3} />}
                  </span>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const UTIL_BARS = [
  { label: "Cotton", v: 78, tone: "green" },
  { label: "Polyester", v: 64, tone: "blue" },
  { label: "Nylon", v: 52, tone: "amber" },
  { label: "Mixed", v: 88, tone: "green" },
  { label: "Jan", v: 41, tone: "blue" },
  { label: "Feb", v: 59, tone: "green" },
  { label: "Mar", v: 73, tone: "blue" },
  { label: "Apr", v: 47, tone: "amber" },
  { label: "May", v: 66, tone: "green" },
  { label: "Dec", v: 82, tone: "blue" },
] as const

function UtilizationChart() {
  const toneMap = {
    green: "bg-signal-green",
    blue: "bg-signal-blue",
    amber: "bg-signal-yellow",
  }
  return (
    <div className="flex items-end justify-between gap-1.5" style={{ height: 120 }}>
      {UTIL_BARS.map((b) => (
        <div key={b.label} className="flex flex-1 flex-col items-center justify-end gap-1.5">
          <div
            className={cn("w-full rounded-sm", toneMap[b.tone])}
            style={{ height: `${Math.round((b.v / 100) * 96)}px` }}
          />
          <span className="w-full truncate text-center font-mono text-[7px] uppercase tracking-wide text-muted-foreground">
            {b.label}
          </span>
        </div>
      ))}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Center column pieces                                                */
/* ------------------------------------------------------------------ */
const FLOW_NODES = [
  { label: "Sensor Intake", icon: Antenna },
  { label: "Ollama Evaluation", icon: BrainCircuit },
  { label: "Contract Matching", icon: Crosshair, active: true },
  { label: "Secured Staging", icon: Database },
  { label: "Outbox Dispatch", icon: ShieldCheck },
]

function TransactionFlow() {
  return (
    <div className="flex items-center justify-between gap-1">
      {FLOW_NODES.map((node, i) => (
        <div key={node.label} className="flex flex-1 items-center">
          <div className="flex flex-1 flex-col items-center gap-2 text-center">
            <div
              className={cn(
                "flex h-12 w-12 items-center justify-center rounded-lg border",
                node.active
                  ? "border-signal-blue/50 bg-signal-blue/10 text-signal-blue shadow-[0_0_20px_-6px] shadow-signal-blue"
                  : "border-border bg-secondary/50 text-muted-foreground",
              )}
            >
              <node.icon className="h-5 w-5" />
            </div>
            <span className="font-mono text-[8px] uppercase leading-tight tracking-wide text-muted-foreground">
              {node.label}
            </span>
          </div>
          {i < FLOW_NODES.length - 1 && (
            <div className="mx-0.5 mb-4 h-px flex-shrink-0 basis-4 bg-gradient-to-r from-border to-signal-blue/40" />
          )}
        </div>
      ))}
    </div>
  )
}

function AllocationChart() {
  const points = [22, 28, 26, 34, 40, 38, 46, 52, 58, 55, 64, 70, 74, 82, 88, 92]
  const w = 320
  const h = 120
  const max = 100
  const step = w / (points.length - 1)
  const coords = points.map((p, i) => [i * step, h - (p / max) * h])
  const line = coords.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ")
  const area = `${line} L${w},${h} L0,${h} Z`
  return (
    <svg
      viewBox={`0 0 ${w} ${h}`}
      className="h-full w-full"
      preserveAspectRatio="none"
      role="img"
      aria-label="Allocation rate trend"
    >
      <defs>
        <linearGradient id="alloc-fill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--signal-green)" stopOpacity="0.35" />
          <stop offset="100%" stopColor="var(--signal-green)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={area} fill="url(#alloc-fill)" />
      <path d={line} fill="none" stroke="var(--signal-green)" strokeWidth="1.75" strokeLinejoin="round" />
    </svg>
  )
}

/* ------------------------------------------------------------------ */
/* Right column pieces                                                 */
/* ------------------------------------------------------------------ */
const AUTH_ROWS = [
  { name: "MILL NETWORK DELTA", key: "encryptedhash_0911", status: "ACTIVE", mult: "1.05x" },
  { name: "DELTA LOGISTICS CORP", key: "encryptedhash_0911", status: "REVOKED", mult: "0.98x" },
  { name: "GAMMA RECLAIM NODE", key: "encryptedhash_2205", status: "ACTIVE", mult: "1.12x" },
]

function AuthLogTable() {
  return (
    <div className="overflow-hidden rounded-md border border-border">
      <table className="w-full border-collapse">
        <thead>
          <tr className="bg-secondary/60 text-left">
            <th className="px-3 py-2 font-mono text-[9px] font-semibold uppercase tracking-wide text-muted-foreground">
              Key Status
            </th>
            <th className="px-3 py-2 font-mono text-[9px] font-semibold uppercase tracking-wide text-muted-foreground">
              Status
            </th>
            <th className="px-3 py-2 text-right font-mono text-[9px] font-semibold uppercase tracking-wide text-muted-foreground">
              Multiplier
            </th>
          </tr>
        </thead>
        <tbody>
          {AUTH_ROWS.map((r) => (
            <tr key={r.name} className="border-t border-border align-top">
              <td className="px-3 py-2.5">
                <div className="font-mono text-[11px] text-foreground">{r.name}</div>
                <div className="font-mono text-[9px] text-muted-foreground">API key: {r.key}</div>
              </td>
              <td className="px-3 py-2.5">
                <span
                  className={cn(
                    "inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold",
                    r.status === "ACTIVE" ? "text-signal-green" : "text-signal-red",
                  )}
                >
                  {r.status}
                  <span
                    className={cn(
                      "h-1.5 w-1.5 rounded-full",
                      r.status === "ACTIVE" ? "bg-signal-green" : "bg-signal-red",
                    )}
                  />
                </span>
              </td>
              <td className="px-3 py-2.5 text-right font-mono text-[11px] tabular-nums text-foreground">{r.mult}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

const LEDGER_ROWS = [
  { id: "e102", routine: "BALE_ALLOCATED", status: "PROCESSED", retry: "0/3", note: "" },
  { id: "e103", routine: "BALE_ALLOCATED", status: "FAILED", retry: "2/3", note: "Retrying in 15s" },
  { id: "e104", routine: "BALE_ORPHANED", status: "PENDING", retry: "0/3", note: "" },
  { id: "e105", routine: "CONTRACT_MATCH", status: "PROCESSED", retry: "0/3", note: "" },
]

function ledgerTone(status: string) {
  if (status === "PROCESSED") return "text-signal-green"
  if (status === "FAILED") return "text-signal-red"
  return "text-signal-yellow"
}
function ledgerDot(status: string) {
  if (status === "PROCESSED") return "bg-signal-green"
  if (status === "FAILED") return "bg-signal-red"
  return "bg-signal-yellow"
}

function LedgerTable() {
  return (
    <div className="overflow-hidden rounded-md border border-border">
      <table className="w-full border-collapse">
        <thead>
          <tr className="bg-secondary/60 text-left">
            {["Event ID", "Routing Routine", "Status", "Retries"].map((h) => (
              <th
                key={h}
                className="px-3 py-2 font-mono text-[9px] font-semibold uppercase tracking-wide text-muted-foreground"
              >
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {LEDGER_ROWS.map((r) => (
            <tr key={r.id} className="border-t border-border">
              <td className="px-3 py-2.5 font-mono text-[11px] text-foreground">{r.id}</td>
              <td className="px-3 py-2.5 font-mono text-[10px] text-muted-foreground">{r.routine}</td>
              <td className="px-3 py-2.5">
                <span
                  className={cn(
                    "inline-flex items-center gap-1.5 font-mono text-[10px] font-semibold",
                    ledgerTone(r.status),
                  )}
                >
                  {r.status}
                  <span
                    className={cn(
                      "h-1.5 w-1.5 rounded-full",
                      ledgerDot(r.status),
                      r.status === "FAILED" && "animate-pulse",
                    )}
                  />
                </span>
              </td>
              <td className="px-3 py-2.5">
                <div className="font-mono text-[11px] tabular-nums text-foreground">{r.retry}</div>
                {r.note && <div className="font-mono text-[9px] text-signal-red">{r.note}</div>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Main view                                                           */
/* ------------------------------------------------------------------ */
export function DashboardView() {
  const [tick, setTick] = useState(0)
  useEffect(() => {
    const id = setInterval(() => setTick((t) => t + 1), 2500)
    return () => clearInterval(id)
  }, [])

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      {/* LEFT COLUMN */}
      <SectionPanel index="1" title="SPEC MATRIX EVALUATION ENGINE" className="lg:col-span-4">
        <SubLabel live>Raw Material Telemetry Intake</SubLabel>
        <div className="mb-4 grid grid-cols-3 gap-2.5">
          <MetricCard label="Purity Metrics" value="98.6%" tone="green" />
          <MetricCard label="Color Accuracy" value="97.1%" tone="green" />
          <MetricCard label="Spandex Contam." value="0.4%" tone="amber" />
        </div>

        <SubLabel>Bale Spec Matching Matrix</SubLabel>
        <div className="mb-4">
          <SpecMatchingMatrix />
        </div>

        <SubLabel>Active Contract Utilization</SubLabel>
        <div className="mb-4">
          <UtilizationChart />
        </div>

        <div className="flex items-center justify-between rounded-md border border-border bg-secondary/40 px-3 py-2.5">
          <span className="font-mono text-[10px] uppercase tracking-wide text-muted-foreground">
            Acid Transaction Isolation: <span className="font-semibold text-signal-green">ACTIVE</span>
          </span>
        </div>
        <div className="mt-2 flex items-center gap-2 rounded-md border border-signal-blue/25 bg-signal-blue/5 px-3 py-2.5">
          <Database className="h-3.5 w-3.5 text-signal-blue" />
          <span className="font-mono text-[10px] font-semibold uppercase tracking-wide text-signal-blue">
            51 GB Local Model Loaded
          </span>
        </div>
      </SectionPanel>

      {/* CENTER COLUMN */}
      <SectionPanel index="2" title="MARKET ROUTING TRANSACTION FLOW" className="lg:col-span-5">
        <div className="mb-4 flex items-center justify-between">
          <span className="font-mono text-[10px] uppercase tracking-wide text-muted-foreground">
            ACID Transaction boundary <span className="text-muted-foreground/70">(Serializable SQL)</span>
          </span>
        </div>

        <div className="mb-5 flex flex-wrap gap-2">
          <Badge tone="green" icon={<CheckCircle2 className="h-3 w-3" />}>
            Serializable Isolation <span className="ml-1 font-semibold text-signal-green">ACTIVE</span>
          </Badge>
          <Badge tone="blue" icon={<CheckCircle2 className="h-3 w-3" />}>
            Real-time ERP Sync <span className="ml-1 font-semibold text-signal-blue">ACTIVE</span>
          </Badge>
        </div>

        <div className="rounded-lg border border-dashed border-border bg-secondary/20 p-4">
          <TransactionFlow />
          <div className="mt-4 flex justify-center">
            <Badge tone="green" icon={<Check className="h-3 w-3" strokeWidth={3} />}>
              <span className="font-semibold text-signal-green">SPEC MATCH SUCCESS</span>
            </Badge>
          </div>
        </div>

        <div className="mt-4 rounded-lg border border-border bg-secondary/20 p-4">
          <div className="mb-3 flex flex-wrap items-center gap-x-6 gap-y-1">
            <span className="font-mono text-[10px] uppercase tracking-wide text-muted-foreground">
              System Status: <span className="font-semibold text-signal-green">TRANSACTIONAL ENGINE ONLINE</span>
            </span>
            <span className="font-mono text-[10px] uppercase tracking-wide text-muted-foreground">
              Outbox Worker: <span className="font-semibold text-signal-green">ACTIVE</span>
            </span>
          </div>
          <SubLabel>Allocation Rate</SubLabel>
          <div className="flex gap-2">
            <div className="flex flex-col justify-between py-0.5 font-mono text-[8px] tabular-nums text-muted-foreground">
              {["100%", "80%", "60%", "40%", "20%", "0%"].map((y) => (
                <span key={y}>{y}</span>
              ))}
            </div>
            <div className="h-[120px] flex-1">
              <AllocationChart />
            </div>
          </div>
          <div className="mt-1.5 flex justify-between pl-8 font-mono text-[8px] tabular-nums text-muted-foreground">
            {["10m", "12m", "14m", "16m", "18m", "20m"].map((x) => (
              <span key={x}>{x}</span>
            ))}
          </div>
        </div>
      </SectionPanel>

      {/* RIGHT COLUMN */}
      <div className="flex flex-col gap-4 lg:col-span-3">
        <SectionPanel
          index="3"
          title="SECURE API VAULT STATUS"
          right={
            <span className="inline-flex items-center gap-1 font-mono text-[10px] text-signal-green">
              Key status <CheckCircle2 className="h-3.5 w-3.5" />
            </span>
          }
        >
          <div className="mb-3 flex items-center justify-between rounded-md border border-border bg-secondary/40 px-3 py-2.5">
            <span className="font-mono text-[11px] font-semibold text-foreground">FactoryBiddingGateway</span>
            <ShieldCheck className="h-4 w-4 text-signal-green" />
          </div>

          <SubLabel>Gateway Access Authentication Logs</SubLabel>
          <AuthLogTable />

          <button
            type="button"
            className="mt-3 flex w-full items-center justify-between rounded-md border border-border bg-secondary/40 px-3 py-2.5 text-left transition-colors hover:bg-secondary"
          >
            <span className="inline-flex items-center gap-2 font-mono text-[10px] uppercase tracking-wide text-muted-foreground">
              <Clock className="h-3.5 w-3.5" />
              Key Rotation Complete <span className="text-foreground">- 2m ago</span>
            </span>
            <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
          </button>
        </SectionPanel>

        <SectionPanel index="4" title="LIVE OUTBOX LEDGER" className="flex-1">
          <SubLabel>Tracking Background Events</SubLabel>
          <LedgerTable />
          <div className="mt-3 flex justify-end">
            <Sparkles className="h-4 w-4 text-muted-foreground/60" />
          </div>
        </SectionPanel>
      </div>

      <span className="sr-only">{tick}</span>
    </div>
  )
}
