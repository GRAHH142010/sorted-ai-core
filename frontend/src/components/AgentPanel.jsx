import React, { useEffect, useRef, useState } from 'react';

export const AGENT_CYCLES = [
  {
    id: 'AGNT_RECON',
    label: '🔍 [AGNT_RECON] Scanning conveyor telemetry for anomalous trace contamination...',
    phase: 'SENSOR',
    sql: [
      '-- [AGNT_RECON] ingesting conveyor raw signatures',
      '-- verifying trace integrity across sensor matrix',
      "SELECT bale_id, spandex_pct, purity_score FROM conveyor_stream",
      "  WHERE ingested_at > NOW() - INTERVAL '5 seconds'",
      "  ORDER BY ingested_at DESC LIMIT 50;",
    ],
  },
  {
    id: 'OLLAMA_51GB',
    label: '🧠 [OLLAMA_51GB] Running local inference pass on fiber signature ratios...',
    phase: 'OLLAMA',
    sql: [
      '-- [OLLAMA_51GB] launching local model evaluation (51GB weights)',
      '-- conditioning latent feature bundles via fiber signature vectors',
      "SELECT model_id, inference_ms, confidence FROM ollama_log",
      "  WHERE model_id = 'qwen2.5:72b' ORDER BY ran_at DESC LIMIT 1;",
    ],
  },
  {
    id: 'SERIAL_ENGINE',
    label: "⚡ [SERIAL_ENGINE] Requesting multi-row lock allocation on 'factory_gateways' table...",
    phase: 'CONTRACT',
    sql: [
      'BEGIN TRANSACTION ISOLATION LEVEL SERIALIZABLE;',
      "SELECT gateway_id, api_key_hash, multiplier",
      "  FROM factory_bidding_gateways",
      "  WHERE api_key_status = 'ACTIVE'",
      "  FOR UPDATE;",
    ],
  },
  {
    id: 'POSTGRES_CORE',
    label: '💾 [POSTGRES_CORE] Executing atomic transaction block under SERIALIZABLE isolation...',
    phase: 'CONTRACT',
    sql: [
      "INSERT INTO outbox_events (id, payload, status)",
      "  VALUES ('evt_4091_a',",
      '    \'{"bale_id": "BALE_#4091", "target": "MILL_ALPHA"}\',',
      "    'PENDING');",
      'COMMIT;',
    ],
    warning: [
      'ROLLBACK; -- [CRITICAL: TRANSACTION ABORTED - EXCEEDED CONTAMINATION LIMIT]',
      "INSERT INTO outbox_events (id, payload, status)",
      "  VALUES ('evt_4093_f',",
      "    '{\"reason\": \"ORPHANED_TRACE\"}',",
      "    'FAILED');",
    ],
  },
  {
    id: 'OUTBOX_WORKER',
    label: '📬 [OUTBOX_WORKER] Staging webhook payload for external factory ERP postback...',
    phase: 'CONTRACT',
    sql: [
      '-- [OUTBOX_WORKER] routing outbound ERP webhook payload',
      "UPDATE outbox_events SET status = 'DISPATCHED', dispatched_at = NOW()",
      "  WHERE status = 'PENDING'",
      "  RETURNING id, payload, dispatched_at;",
      "INSERT INTO outbox_events (id, payload, status)",
      "  VALUES ('evt_4092_b',",
      '    \'{"bale_id": "BALE_#4092", "target": "MILL_BETA"}\',',
      "    'PENDING');",
    ],
  },
];

const PIPELINE_NODES = [
  { label: 'Sensor Intake', phase: 'SENSOR', icon: '◈' },
  { label: 'Ollama Evaluation', phase: 'OLLAMA', icon: '◉' },
  { label: 'Contract Matching', phase: 'CONTRACT', icon: '◆' },
];

function classifyLine(line) {
  if (
    line.includes('ROLLBACK') ||
    line.includes('FAILED') ||
    line.includes('CRITICAL') ||
    line.includes('ABORTED') ||
    line.includes('ORPHANED')
  )
    return 'text-[#f87171]';
  if (
    line.includes('COMMIT') ||
    line.trim().startsWith('INSERT INTO outbox_events') ||
    line.includes("'PENDING')") ||
    line.includes('DISPATCHED')
  )
    return 'text-[#34d399]';
  if (line.trim().startsWith('--')) return 'text-[#6b7280]';
  return 'text-[#ffffff]';
}

export default function AgentPanel({ spandexContamination, gateways }) {
  const [activeStep, setActiveStep] = useState(0);
  const [terminalLines, setTerminalLines] = useState([]);
  const [tick, setTick] = useState(0);
  const terminalRef = useRef(null);

  // Advance the state machine every 1500ms
  useEffect(() => {
    const id = setInterval(() => {
      setActiveStep((prev) => (prev + 1) % AGENT_CYCLES.length);
      setTick((t) => t + 1);
    }, 1500);
    return () => clearInterval(id);
  }, []);

  // Emit SQL lines whenever the active step changes
  useEffect(() => {
    const cycle = AGENT_CYCLES[activeStep];
    const alertTrigger =
      spandexContamination > 2.2 || (gateways && gateways.some((g) => g.status === 'REVOKED'));
    const timestamp = new Date().toISOString().split('T')[1].slice(0, 12);

    const header = `-- [${'T+' + String(tick).padStart(4, '0')}] ${timestamp}  step=${cycle.id}`;
    const lines = [header, ...cycle.sql];
    if (cycle.warning && alertTrigger) lines.push(...cycle.warning);

    setTerminalLines((prev) => [...prev, ...lines].slice(-40));
  }, [activeStep]);

  // Keep terminal scrolled to bottom
  useEffect(() => {
    if (terminalRef.current)
      terminalRef.current.scrollTop = terminalRef.current.scrollHeight;
  }, [terminalLines]);

  const currentCycle = AGENT_CYCLES[activeStep];

  return (
    <div className="rounded-2xl bg-[#020405] border border-[#0d2e1c] shadow-[0_0_40px_rgba(52,211,153,0.10)] p-5 space-y-5">
      {/* ── HEADER ── */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <p className="text-[#34d399] text-[9px] uppercase tracking-[0.32em] font-bold">
            AUTONOMOUS AGENT ACTIVE STATE
          </p>
          <h2 className="text-white text-sm font-black tracking-tight mt-1">
            Agent Operations &amp; Live SQL Execution Stream
          </h2>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <span className="inline-flex h-1.5 w-1.5 rounded-full bg-[#34d399] animate-ping" />
          <span className="text-[9px] uppercase tracking-[0.28em] text-[#555]">
            Realtime pipeline heartbeat
          </span>
        </div>
      </div>

      {/* ── ACTIVE TRACE BADGE ── */}
      <div className="rounded-xl bg-[#070c09] border border-[#122218] px-4 py-3 flex flex-col sm:flex-row sm:items-center gap-3">
        <span className="text-[9px] uppercase tracking-[0.3em] text-[#34d399] font-bold shrink-0">
          {currentCycle.id}
        </span>
        <p className="text-white text-[12px] leading-5 flex-1">{currentCycle.label}</p>
        <span className="text-[9px] uppercase tracking-[0.25em] text-[#555] shrink-0 border border-[#1a1a1a] rounded px-2 py-0.5">
          PHASE: {currentCycle.phase}
        </span>
      </div>

      {/* ── PIPELINE FLOW NODES ── */}
      <div className="grid grid-cols-3 gap-3">
        {PIPELINE_NODES.map((node) => {
          const isActive = node.phase === currentCycle.phase;
          return (
            <div
              key={node.phase}
              className={`rounded-xl px-3 py-3 text-center transition-all duration-300 ${
                isActive
                  ? 'border border-[#34d399]/40 bg-[#071410] shadow-[0_0_22px_rgba(52,211,153,0.22)] animate-pulse'
                  : 'border border-[#111] bg-[#050505]'
              }`}
            >
              <div
                className={`text-lg mb-1 ${isActive ? 'text-[#34d399]' : 'text-[#333]'}`}
              >
                {node.icon}
              </div>
              <div
                className={`text-[9px] uppercase tracking-[0.2em] font-bold ${
                  isActive ? 'text-[#34d399]' : 'text-[#555]'
                }`}
              >
                {node.label}
              </div>
              {isActive && (
                <div className="mt-1.5 h-0.5 rounded-full bg-[#34d399]/60 animate-pulse" />
              )}
            </div>
          );
        })}
      </div>

      {/* ── CORE TRANSACTION TERMINAL ── */}
      <div className="rounded-xl bg-[#000000] border-0 overflow-hidden">
        <div className="flex items-center justify-between px-4 py-2.5 bg-[#050505] border-b border-[#0d0d0d]">
          <div className="flex items-center gap-2">
            <span className="inline-flex h-2 w-2 rounded-full bg-[#f87171]" />
            <span className="inline-flex h-2 w-2 rounded-full bg-[#fbbf24]" />
            <span className="inline-flex h-2 w-2 rounded-full bg-[#34d399]" />
          </div>
          <span className="text-[9px] uppercase tracking-[0.32em] text-[#444]">
            👁️ CORE TRANSACTION TERMINAL
          </span>
          <span className="text-[9px] text-[#34d399] font-mono">
            {currentCycle.id}
          </span>
        </div>
        <div
          ref={terminalRef}
          className="h-[260px] overflow-y-auto px-4 py-3 font-mono text-[11px] leading-[1.65] selection:bg-emerald-500 selection:text-black"
          style={{ scrollbarWidth: 'thin', scrollbarColor: '#1a1a1a #000' }}
        >
          {terminalLines.map((line, i) => {
            const isHeader = line.trim().startsWith('-- [T+');
            return (
              <div
                key={i}
                className={
                  isHeader
                    ? 'text-[#2a5c3f] mt-3 first:mt-0'
                    : classifyLine(line)
                }
              >
                {isHeader ? line : <span>&nbsp;&nbsp;{line}</span>}
              </div>
            );
          })}
          {/* blinking cursor */}
          <span className="inline-block w-2 h-3 bg-[#34d399] animate-pulse ml-2 align-middle" />
        </div>
      </div>
    </div>
  );
}
