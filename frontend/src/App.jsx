import React, { useState, useEffect } from 'react';
import AgentPanel from './components/AgentPanel';

const INITIAL_GATEWAYS = [
  { id: 'gw-alpha', name: 'MILL NETWORK ALPHA',   key: 'encrypted_hash_0911', multiplier: 1.05, status: 'ACTIVE'  },
  { id: 'gw-delta', name: 'DELTA LOGISTICS CORP',  key: 'encrypted_hash_x842', multiplier: 0.98, status: 'REVOKED' },
  { id: 'gw-gamma', name: 'GAMMA RECLAIM NODE',    key: 'encrypted_hash_2205', multiplier: 1.12, status: 'ACTIVE'  },
];

const INITIAL_BALES = [
  { id: 'BALE_#4091', purity: '98.6%', color: '97.1%', spandex: '0.4%', status: 'ALLOCATED'  },
  { id: 'BALE_#4092', purity: '99.1%', color: '95.4%', spandex: '0.2%', status: 'ALLOCATED'  },
  { id: 'BALE_#4093', purity: '94.2%', color: '89.0%', spandex: '4.1%', status: 'ORPHANED'   },
  { id: 'BALE_#4094', purity: '97.8%', color: '96.2%', spandex: '0.5%', status: 'PROCESSING' },
];

const INITIAL_LEDGER = [
  { id: 'e102', routine: 'BALE_ALLOCATED_TO_FACTORY', status: 'PROCESSED', retries: '0/3', timestamp: '2026-07-03T12:04:01Z' },
  { id: 'e103', routine: 'BALE_ALLOCATED_TO_FACTORY', status: 'FAILED',    retries: '2/3', timestamp: '2026-07-03T12:04:15Z' },
  { id: 'e104', routine: 'BALE_ORPHANED_ROUTINE',     status: 'PENDING',   retries: '0/3', timestamp: '2026-07-03T12:04:30Z' },
  { id: 'e105', routine: 'CONTRACT_MATCH_DISPATCH',   status: 'PROCESSED', retries: '0/3', timestamp: '2026-07-03T12:04:45Z' },
];

export default function App() {
  const [activeTab, setActiveTab]               = useState('DASHBOARD');
  const [spandexContamination, setSpandex]      = useState(0.4);
  const [gateways, setGateways]                 = useState(INITIAL_GATEWAYS);
  const [bales, setBales]                       = useState(INITIAL_BALES);
  const [outboxLedger, setOutboxLedger]         = useState(INITIAL_LEDGER);

  // Live bale generator driven by slider + gateway state
  useEffect(() => {
    const id = setInterval(() => {
      setBales((prev) => {
        const nextId  = `BALE_#${Math.floor(4095 + Math.random() * 1000)}`;
        const spx     = +(spandexContamination + (Math.random() * 0.4 - 0.2)).toFixed(1);
        const activeGw = gateways.some((g) => g.status === 'ACTIVE');
        const status  = !activeGw ? 'FAILED_SECURITY' : spx > 1.5 ? 'ORPHANED' : 'ALLOCATED';
        return [
          {
            id: nextId,
            purity: `${(95 + Math.random() * 4).toFixed(1)}%`,
            color:  `${(94 + Math.random() * 5).toFixed(1)}%`,
            spandex: `${spx}%`,
            status,
          },
          ...prev.slice(0, 3),
        ];
      });
    }, 3000);
    return () => clearInterval(id);
  }, [spandexContamination, gateways]);

  const toggleGateway = (id) =>
    setGateways((prev) =>
      prev.map((g) =>
        g.id === id ? { ...g, status: g.status === 'ACTIVE' ? 'REVOKED' : 'ACTIVE' } : g
      )
    );

  const downloadFile = (content, fileName, contentType) => {
    const blob = new Blob([content], { type: contentType });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href = url; a.download = fileName; a.click();
    URL.revokeObjectURL(url);
  };

  const exportAuditLog = (format) => {
    const payload = { generatedAt: new Date().toISOString(), isolationLevel: 'SERIALIZABLE', activeGateways: gateways, ledgerHistory: outboxLedger };
    if (format === 'json') {
      downloadFile(JSON.stringify(payload, null, 2), 'sorted_ai_audit_manifest.json', 'application/json');
    } else {
      const md = `# SORTED AI // TRANSACTION EXPORT AUDIT\n\nGenerated: ${payload.generatedAt}\n\n## LEDGER LOGS\n` +
        outboxLedger.map((e) => `- **${e.id}**: ${e.routine} | ${e.status} (Retries: ${e.retries})`).join('\n');
      downloadFile(md, 'sorted_ai_audit_report.md', 'text/markdown');
    }
  };

  return (
    <div className="min-h-screen bg-[#000000] text-[#888888] font-mono p-4 md:p-6 selection:bg-emerald-500 selection:text-black">

      {/* ════════════════════════ HEADER ════════════════════════ */}
      <header className="border border-[#1a1a1a] bg-[#060606] p-5 rounded-2xl mb-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-white text-sm font-black tracking-tight uppercase">
              SORTED AI // CLEARINGHOUSE SYSTEM
            </h1>
            <span className="px-2 py-0.5 text-[9px] font-bold border border-emerald-500/30 text-emerald-400 rounded-full animate-pulse">
              LIVE NODE
            </span>
          </div>
          <p className="text-[10px] text-[#555] mt-0.5">
            High-Velocity Allocation Ledger &amp; Verification Terminal
          </p>
        </div>
        <nav className="flex gap-1.5 bg-black p-1 border border-[#1a1a1a] rounded-xl">
          {['DASHBOARD', 'API GATEWAYS', 'OUTBOX LEDGER'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-3 py-1.5 rounded-lg text-[10px] font-bold tracking-wide transition-all ${
                activeTab === tab ? 'bg-[#141414] text-white' : 'text-[#666] hover:text-white'
              }`}
            >
              {tab}
            </button>
          ))}
        </nav>
      </header>

      {/* ════════════════════════ DASHBOARD ════════════════════════ */}
      {activeTab === 'DASHBOARD' && (
        <div className="space-y-6">

          {/* ── ROW 1: STRESS TESTER ── */}
          <div className="border border-[#1a1a1a] bg-[#060606] rounded-2xl p-5">
            <h2 className="text-white text-[10px] font-bold uppercase tracking-widest mb-1">
              ⚡ Telemetry Injection &amp; Stress Tester
            </h2>
            <p className="text-[10px] text-[#555] mb-4">
              Adjust baseline spandex contamination to simulate processing degradation.
            </p>
            <input
              type="range" min="0.1" max="5.0" step="0.1"
              value={spandexContamination}
              onChange={(e) => setSpandex(parseFloat(e.target.value))}
              className="w-full h-1 bg-[#1a1a1a] rounded-full appearance-none cursor-pointer accent-emerald-500"
            />
            <div className="flex justify-between text-[10px] uppercase tracking-wider mt-2">
              <span>
                Injector Point:{' '}
                <span className="text-white font-bold">{spandexContamination}%</span>
              </span>
              <span className={spandexContamination > 1.5 ? 'text-[#f87171] font-bold' : 'text-[#34d399]'}>
                {spandexContamination > 1.5 ? 'STRESS: ORPHAN ROUTINES ACTIVE' : 'NOMINAL CAPACITY'}
              </span>
            </div>
          </div>

          {/* ── ROW 2: AGENT PANEL (full-width) ── */}
          <AgentPanel spandexContamination={spandexContamination} gateways={gateways} />

          {/* ── ROW 3: SENSOR MATRIX + GATEWAY STATUS ── */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">

            {/* Inbound Sensor Matrix */}
            <div className="lg:col-span-7 border border-[#1a1a1a] bg-[#060606] rounded-2xl p-5">
              <h2 className="text-white text-[10px] font-bold uppercase tracking-widest border-b border-[#1a1a1a] pb-3 mb-4">
                Inbound Sensor Matrix Pass
              </h2>
              <div className="space-y-2.5">
                {bales.map((b, i) => (
                  <div key={i} className="flex justify-between items-center p-3 bg-black border border-[#111] rounded-xl">
                    <div>
                      <span className="text-white font-bold text-[11px]">{b.id}</span>
                      <div className="text-[9px] text-[#555] mt-0.5">
                        Purity: {b.purity} &nbsp;|&nbsp; Color: {b.color}
                      </div>
                    </div>
                    <div className="text-right">
                      <span className="text-white font-bold text-[11px] block">
                        Spandex: {b.spandex}
                      </span>
                      <span className={`inline-block mt-1 px-2 py-0.5 rounded-full text-[9px] font-bold border ${
                        b.status === 'ALLOCATED'  ? 'border-emerald-500/20 text-[#34d399]' :
                        b.status === 'PROCESSING' ? 'border-sky-500/20 text-sky-400'       :
                                                    'border-rose-500/20 text-[#f87171]'
                      }`}>
                        {b.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Gateway Quick-Look */}
            <div className="lg:col-span-5 border border-[#1a1a1a] bg-[#060606] rounded-2xl p-5">
              <h2 className="text-white text-[10px] font-bold uppercase tracking-widest mb-3">
                Active Gateway Lock Status
              </h2>
              <div className="space-y-2">
                {gateways.map((g) => (
                  <div key={g.id} className="flex justify-between items-center text-[11px] p-2.5 bg-black border border-[#111] rounded-xl">
                    <span className="text-zinc-300 font-bold">{g.name}</span>
                    <span className={`px-2 py-0.5 rounded text-[9px] font-bold border ${
                      g.status === 'ACTIVE' ? 'border-emerald-500/30 text-[#34d399]' : 'border-rose-500/30 text-[#f87171]'
                    }`}>
                      {g.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ════════════════════════ API GATEWAYS ════════════════════════ */}
      {activeTab === 'API GATEWAYS' && (
        <div className="border border-[#1a1a1a] bg-[#060606] rounded-2xl p-6 space-y-5">
          <div>
            <h2 className="text-white text-sm font-bold uppercase tracking-tight">
              Secure API Vault Authentication Registry
            </h2>
            <p className="text-[10px] text-[#555] mt-0.5">
              Toggle live communication lines across external ERP clearing networks.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {gateways.map((g) => (
              <div
                key={g.id}
                className={`p-5 bg-black border rounded-xl transition-all ${
                  g.status === 'ACTIVE' ? 'border-[#1a1a1a]' : 'border-rose-950/40 opacity-60'
                }`}
              >
                <div className="flex justify-between items-start mb-3">
                  <div>
                    <h3 className="text-white font-bold text-[11px] tracking-tight">{g.name}</h3>
                    <code className="text-[9px] text-[#555] block mt-0.5">Token: {g.key}</code>
                  </div>
                  <span className={`px-2 py-0.5 rounded-full text-[9px] font-bold border ${
                    g.status === 'ACTIVE' ? 'border-emerald-500/30 text-[#34d399]' : 'border-rose-500/30 text-[#f87171]'
                  }`}>
                    {g.status}
                  </span>
                </div>
                <div className="flex justify-between items-center pt-3 border-t border-[#111] mt-3">
                  <span className="text-[10px]">
                    Multiplier: <span className="text-white font-bold">{g.multiplier}x</span>
                  </span>
                  <button
                    onClick={() => toggleGateway(g.id)}
                    className={`px-3 py-1 rounded text-[9px] font-bold border tracking-wide transition-all ${
                      g.status === 'ACTIVE'
                        ? 'border-rose-900 text-[#f87171] hover:bg-rose-950/20'
                        : 'border-emerald-900 text-[#34d399] hover:bg-emerald-950/20'
                    }`}
                  >
                    {g.status === 'ACTIVE' ? '[ REVOKE ACCESS KEY ]' : '[ AUTHORIZE KEY ]'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ════════════════════════ OUTBOX LEDGER ════════════════════════ */}
      {activeTab === 'OUTBOX LEDGER' && (
        <div className="border border-[#1a1a1a] bg-[#060606] rounded-2xl p-6 space-y-5">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-[#1a1a1a] pb-4">
            <div>
              <h2 className="text-white text-sm font-bold uppercase tracking-tight">
                Transactional Outbox Event History
              </h2>
              <p className="text-[10px] text-[#555] mt-0.5">
                Audit log records for background message transmission pipelines.
              </p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => exportAuditLog('json')}
                className="px-3 py-1 text-[9px] font-bold border border-[#1a1a1a] text-white hover:bg-[#1a1a1a] rounded-lg transition-all"
              >
                [ EXPORT JSON ]
              </button>
              <button
                onClick={() => exportAuditLog('md')}
                className="px-3 py-1 text-[9px] font-bold border border-[#1a1a1a] text-white hover:bg-[#1a1a1a] rounded-lg transition-all"
              >
                [ EXPORT MARKDOWN ]
              </button>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[11px]">
              <thead>
                <tr className="text-[#555] border-b border-[#1a1a1a]">
                  <th className="pb-3 font-medium tracking-wider uppercase">Event ID</th>
                  <th className="pb-3 font-medium tracking-wider uppercase">Dispatch Routine</th>
                  <th className="pb-3 font-medium tracking-wider uppercase">Status</th>
                  <th className="pb-3 font-medium tracking-wider uppercase text-right">Retries</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#111]">
                {outboxLedger.map((log) => (
                  <tr key={log.id} className="hover:bg-[#0a0a0a] transition-colors">
                    <td className="py-3 text-white font-bold">{log.id}</td>
                    <td className="py-3 text-zinc-400">{log.routine}</td>
                    <td className="py-3">
                      <span className={`px-2 py-0.5 rounded-full text-[9px] font-bold border ${
                        log.status === 'PROCESSED'
                          ? 'border-emerald-500/20 text-[#34d399]'
                          : log.status === 'PENDING'
                          ? 'border-amber-500/20 text-amber-400'
                          : 'border-rose-500/20 text-[#f87171]'
                      }`}>
                        {log.status}
                      </span>
                    </td>
                    <td className="py-3 text-right text-[#555]">{log.retries}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

    </div>
  );
}
