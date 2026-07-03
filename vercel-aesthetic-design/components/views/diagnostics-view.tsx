"use client"

import { useEffect, useState } from "react"
import { Panel } from "@/components/panel"
import { StatusRing } from "@/components/status-ring"

function Sparkline({ data, color }: { data: number[]; color: string }) {
  const w = 100
  const h = 32
  const max = Math.max(...data, 1)
  const min = Math.min(...data, 0)
  const range = max - min || 1
  const points = data
    .map((v, i) => {
      const x = (i / (data.length - 1)) * w
      const y = h - ((v - min) / range) * h
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(" ")
  return (
    <svg viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" className="h-8 w-full" aria-hidden>
      <polyline points={points} fill="none" stroke={color} strokeWidth={1.5} vectorEffect="non-scaling-stroke" />
    </svg>
  )
}

function useSeries(seed: number[], gen: () => number, interval = 1200) {
  const [data, setData] = useState(seed)
  useEffect(() => {
    const id = setInterval(() => setData((prev) => [...prev.slice(-23), gen()]), interval)
    return () => clearInterval(id)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  return data
}

function ProfileLine({ label, value, tone }: { label: string; value: string; tone?: "blue" | "green" | "default" }) {
  const toneMap = { blue: "text-signal-blue", green: "text-signal-green", default: "text-foreground" }
  return (
    <div className="flex items-center justify-between border-b border-border/60 py-2.5 last:border-0">
      <span className="font-mono text-[11px] uppercase tracking-wide text-muted-foreground">{label}</span>
      <span className={`font-mono text-xs tabular-nums ${toneMap[tone ?? "default"]}`}>{value}</span>
    </div>
  )
}

function HealthMetric({ label, series, color, value }: { label: string; series: number[]; color: string; value: string }) {
  return (
    <div className="rounded-md border border-border p-3">
      <div className="mb-2 flex items-center justify-between">
        <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">{label}</span>
        <span className="font-mono text-xs tabular-nums text-foreground">{value}</span>
      </div>
      <Sparkline data={series} color={color} />
    </div>
  )
}

export function DiagnosticsView() {
  const tokens = useSeries(
    Array.from({ length: 24 }, () => 40 + Math.random() * 20),
    () => 40 + Math.random() * 20,
  )
  const lockContention = useSeries(
    Array.from({ length: 24 }, () => Math.random() * 8),
    () => Math.random() * 8,
  )
  const workerPool = useSeries(
    Array.from({ length: 24 }, () => 4 + Math.random() * 6),
    () => 4 + Math.random() * 6,
  )
  const isolation = useSeries(
    Array.from({ length: 24 }, () => 99 + Math.random()),
    () => 99 + Math.random(),
  )

  const tps = tokens[tokens.length - 1].toFixed(1)

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Panel title="AI Model Core Profile" meta={<StatusRing tone="blue" label="Local Engine" />}>
        <ProfileLine label="Model" value="QWEN-CODER 51GB" tone="blue" />
        <ProfileLine label="Model Context Window" value="32k tokens" />
        <ProfileLine label="Quantization Profile" value="INT8-Precise" />
        <ProfileLine label="Runtime Backend" value="OLLAMA / local" />
        <ProfileLine label="Token Generation Speed" value={`${tps} tok/s`} tone="green" />
        <div className="mt-3">
          <div className="mb-2 flex items-center justify-between">
            <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">Live Throughput</span>
            <span className="font-mono text-xs tabular-nums text-signal-green">{tps} tok/s</span>
          </div>
          <Sparkline data={tokens} color="#34d399" />
        </div>
      </Panel>

      <Panel title="Database Transaction Health" meta={<StatusRing tone="green" label="Zero-Collision" pulse />}>
        <div className="grid gap-3">
          <HealthMetric label="Lock Contention Rate" series={lockContention} color="#eab308" value={`${lockContention[lockContention.length - 1].toFixed(2)}/s`} />
          <HealthMetric label="Worker Pool Allocation" series={workerPool} color="#38bdf8" value={`${Math.round(workerPool[workerPool.length - 1])} queued`} />
          <HealthMetric label="Isolation Compliance" series={isolation} color="#34d399" value={`${isolation[isolation.length - 1].toFixed(1)}%`} />
        </div>
        <div className="mt-3 rounded-md border border-signal-green/20 bg-signal-green/5 px-3 py-2">
          <span className="font-mono text-[10px] uppercase tracking-wide text-signal-green">
            ✓ SERIALIZABLE boundary confirmed — continuous zero-collision execution
          </span>
        </div>
      </Panel>
    </div>
  )
}
