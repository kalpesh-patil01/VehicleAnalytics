const DOT = {
  car: 'bg-indigo-500',
  truck: 'bg-amber-500',
  motorcycle: 'bg-emerald-500',
  bus: 'bg-sky-500',
};

const COLOR_HEX = {
  blue: '#3b82f6',
  gray: '#6b7280',
  grey: '#6b7280',
  black: '#111827',
  white: '#ffffff',
  red: '#ef4444',
  green: '#22c55e',
  yellow: '#facc15',
  orange: '#f97316',
  silver: '#cbd5e1',
  brown: '#92400e',
};

const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : '-');

export default function DetectionsTable({
  events,
  typeFilter,
  onClearFilter,
  loading,
}) {
  const rows = typeFilter ? events.filter((e) => e.type === typeFilter) : events;

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 px-5 py-4">
        <div>
          <h2 className="text-base font-semibold text-slate-800">Recent Detections</h2>
          <p className="text-xs text-slate-500">
            Line-crossing events saved by the backend, newest first
          </p>
        </div>
        <div className="flex items-center gap-2">
          {typeFilter && (
            <button
              type="button"
              onClick={onClearFilter}
              className="rounded-md bg-indigo-50 px-2 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
            >
              {cap(typeFilter)} only · Clear
            </button>
          )}
          <span className="rounded-md bg-slate-100 px-2 py-1 text-xs font-medium text-slate-600">
            {rows.length} events
          </span>
        </div>
      </div>

      <div className="max-h-96 overflow-auto border-t border-slate-200">
        <table className="w-full min-w-[640px] text-left text-sm">
          <thead className="sticky top-0 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
            <tr>
              {['Track ID', 'Vehicle Class', 'Color', 'Event', 'Timestamp'].map((h) => (
                <th key={h} className="whitespace-nowrap px-5 py-3 font-semibold">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {loading &&
              Array.from({ length: 5 }).map((_, i) => (
                <tr key={i}>
                  <td colSpan={5} className="px-5 py-3">
                    <div className="h-4 animate-pulse rounded bg-slate-100" />
                  </td>
                </tr>
              ))}

            {!loading &&
              rows.map((r) => (
                <tr key={r.key} className="hover:bg-slate-50">
                  <td className="whitespace-nowrap px-5 py-3 font-semibold text-slate-700">
                    #{r.trackId}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3">
                    <span className="inline-flex items-center gap-2 text-slate-700">
                      <span
                        className={`h-2 w-2 rounded-full ${DOT[r.type] || 'bg-slate-400'}`}
                      />
                      {cap(r.type)}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-5 py-3">
                    <span className="inline-flex items-center gap-2 text-slate-700">
                      <span
                        className="h-3 w-3 rounded-full border border-slate-300"
                        style={{
                          background:
                            COLOR_HEX[String(r.color).toLowerCase()] || '#9ca3af',
                        }}
                      />
                      {cap(String(r.color))}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-5 py-3">
                    <code className="text-xs text-slate-600">{r.event}</code>
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-slate-500">
                    {r.time ? r.time.toLocaleString() : '-'}
                  </td>
                </tr>
              ))}

            {!loading && rows.length === 0 && (
              <tr>
                <td colSpan={5} className="px-5 py-10 text-center text-slate-500">
                  No events yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
