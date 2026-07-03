export default function ApiVault({ gateways }) {
  return (
    <div className="bg-zinc-950 border border-zinc-800 p-4 font-mono rounded">
      <h3 className="text-amber-500 text-xs font-bold uppercase tracking-widest border-b border-zinc-800 pb-2 mb-3">
        🔐 Factory API Gateway Vault
      </h3>
      <div className="space-y-2 text-xs">
        {gateways.map((gw) => (
          <div key={gw.id} className="flex justify-between bg-zinc-900 px-3 py-2 rounded">
            <span className="text-zinc-400">{gw.factoryName}</span>
            <span className="text-zinc-500">x{gw.multiplier}</span>
            <span className={gw.status === 'ACTIVE' ? 'text-emerald-400' : 'text-red-400'}>
              {gw.status}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}