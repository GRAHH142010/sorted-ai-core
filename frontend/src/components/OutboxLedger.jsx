export default function OutboxLedger({ events }) {
  return (
    <div className="space-y-1 text-xs max-h-48 overflow-y-auto">
      {events.map((evt) => (
        <div key={evt.id} className="flex justify-between bg-zinc-900 px-3 py-1.5 rounded">
          <span className="text-zinc-500">{evt.id}</span>
          <span className="text-zinc-300">{evt.type}</span>
          <span className={evt.status === 'PROCESSED' ? 'text-emerald-400' : 'text-amber-400'}>
            {evt.status}
          </span>
          <span className="text-zinc-600">retries: {evt.retries}</span>
        </div>
      ))}
    </div>
  )
}