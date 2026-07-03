"use client"

import { useEffect, useRef, useState } from "react"
import { Panel } from "@/components/panel"
import { StatusRing } from "@/components/status-ring"
import { contractFormulas } from "@/lib/clearinghouse-data"

function makeTelemetry() {
  const bale = 4090 + Math.floor(Math.random() * 12)
  return {
    ts: new Date().toISOString().slice(11, 23) + "Z",
    conveyor_id: `CNV_${Math.floor(Math.random() * 8) + 1}`,
    bale: `BALE_#${bale}`,
    sensor: {
      purity: +(94 + Math.random() * 5.5).toFixed(2),
      color_delta_e: +(Math.random() * 3).toFixed(2),
      elastane_ppm: Math.floor(Math.random() * 4200),
      mass_kg: +(340 + Math.random() * 90).toFixed(1),
    },
    isolation: "SERIALIZABLE",
    lock: `lk_${Math.random().toString(16).slice(2, 7)}`,
  }
}

export function MarketEngineView() {
  const [stream, setStream] = useState(() => Array.from({ length: 4 }, makeTelemetry))
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const interval = setInterval(() => {
      setStream((prev) => [...prev.slice(-12), makeTelemetry()])
    }, 1600)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight
  }, [stream])

  return (
    <div className="grid gap-4 xl:grid-cols-[1.7fr_1fr]">
      <Panel
        title="Macro Optimization Matrix"
        meta={<StatusRing tone="green" label="Solving" pulse />}
        bodyClassName="p-0"
      >
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] border-collapse">
            <thead>
              <tr className="border-b border-border text-left">
                {["Contract Formula", "Min Grade Purity", "Max Elastic Contam.", "Target Mass (kg)", "Price / kg"].map((h) => (
                  <th key={h} className="px-4 py-3 font-mono text-[9px] font-semibold uppercase tracking-[0.16em] text-muted-foreground">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {contractFormulas.map((c) => (
                <tr key={c.contract} className="border-b border-border/60 transition-colors hover:bg-secondary/40">
                  <td className="px-4 py-3.5 font-mono text-xs text-foreground">{c.contract}</td>
                  <td className="px-4 py-3.5 font-mono text-xs tabular-nums text-signal-green">≥ {c.minPurity.toFixed(1)}%</td>
                  <td className="px-4 py-3.5 font-mono text-xs tabular-nums text-signal-yellow">≤ {c.maxContam.toFixed(1)}%</td>
                  <td className="px-4 py-3.5 font-mono text-xs tabular-nums text-foreground">{c.targetMass.toLocaleString()}</td>
                  <td className="px-4 py-3.5 font-mono text-xs tabular-nums text-signal-blue">${c.pricePerKg.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <Panel title="Micro-Telemetry Diagnostic Terminal" meta={<span className="font-mono text-[10px] text-muted-foreground">pre-SQL payloads</span>} bodyClassName="p-0">
        <div ref={scrollRef} className="h-[440px] overflow-y-auto bg-background/60 p-4 font-mono text-[11px] leading-relaxed">
          {stream.map((obj, i) => (
            <pre key={i} className="mb-3 whitespace-pre-wrap text-muted-foreground">
              <span className="text-signal-green">{"// "}payload_ingest</span>
              {"\n"}
              {JSON.stringify(obj, null, 2)
                .split("\n")
                .map((line, j) => (
                  <span key={j} className={line.includes('"purity"') || line.includes('"isolation"') ? "text-foreground" : ""}>
                    {line}
                    {"\n"}
                  </span>
                ))}
            </pre>
          ))}
        </div>
      </Panel>
    </div>
  )
}
