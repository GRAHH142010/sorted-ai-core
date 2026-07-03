export default function TelemetryStream({ liveBales }) {
  return (
    <div className="bg-zinc-950 border border-zinc-800 p-4 font-mono rounded">
      <h3 className="text-amber-500 text-xs font-bold uppercase tracking-widest border-b border-zinc-800 pb-2 mb-3">
        📡 Live Bale Telemetry
      </h3>
      <div className="space-y-2 text-xs max-h-64 overflow-y-auto">
        {liveBales.map((bale) => (
          <div key={bale.id} className="flex justify-between bg-zinc-900 px-3 py-2 rounded">
            <span className="text-zinc-400">{bale.id}</span>
            <span className="text-zinc-300">{bale.material}</span>
            <span className="text-zinc-300">{bale.color}</span>
            <span className="text-zinc-300">{bale.weight}kg</span>
            <span className="text-emerald-400">{bale.purity}%</span>
          </div>
        ))}
      </div>
    </div>
  )
}