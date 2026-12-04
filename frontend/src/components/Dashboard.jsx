
import { useEffect, useState } from 'react';
import { Bike, Car, Layers, RefreshCw, Truck, VideoOff } from 'lucide-react';

import DetectionsTable from './DetectionsTable';
import Analytics from './Analytics';

// Optional: URL of an MJPEG/HTTP image stream from your detector, e.g.
// VITE_STREAM_URL=http://127.0.0.1:8000/video_feed
const STREAM_URL = import.meta.env.VITE_STREAM_URL;

export function LiveViewport({ latency, lastUpdated, total }) {
  // off | connecting | live | error
  const [status, setStatus] = useState(STREAM_URL ? 'connecting' : 'off');
  const [attempt, setAttempt] = useState(0);

  const reconnect = () => {
    setStatus('connecting');
    setAttempt((n) => n + 1);
  };

  // Retry automatically 5 seconds after a failure (backend restarted, etc.)
  useEffect(() => {
    if (status !== 'error') return undefined;
    const timer = setTimeout(reconnect, 5000);
    return () => clearTimeout(timer);
  }, [status]);

  const src = STREAM_URL
    ? `${STREAM_URL}${STREAM_URL.includes('?') ? '&' : '?'}t=${attempt}`
    : '';

  const badge = {
    live: ['LIVE', 'bg-rose-500'],
    connecting: ['Connecting...', 'bg-amber-500'],
    error: ['Stream offline', 'bg-slate-400'],
  }[status];

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-800">
            Live Camera Viewport
          </h2>
          <p className="text-xs text-slate-500">
            Annotated detection stream from your backend
          </p>
        </div>
        {STREAM_URL && (
          <button
            type="button"
            onClick={reconnect}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
          >
            <RefreshCw size={13} /> Reconnect
          </button>
        )}
      </div>

      <div className="relative aspect-video w-full overflow-hidden rounded-xl bg-slate-100 ring-1 ring-slate-200">
        {STREAM_URL && (
          <img
            key={attempt}
            src={src}
            alt="Live vehicle detection stream"
            onLoad={() => setStatus('live')}
            onError={() => setStatus('error')}
            className={status === 'live' ? 'h-full w-full object-contain' : 'hidden'}
          />
        )}

        {status !== 'live' && (
          <div className="grid h-full place-items-center p-6 text-center text-sm text-slate-500">
            <div>
              <VideoOff size={28} className="mx-auto mb-2 text-slate-400" />
              {status === 'off' &&
                'No video stream configured. Add VITE_STREAM_URL to your .env file.'}
              {status === 'connecting' && 'Connecting to the detection stream...'}
              {status === 'error' &&
                'Cannot reach the stream. Make sure the detection script is running. Retrying every 5 seconds.'}
            </div>
          </div>
        )}

        {badge && (
          <span className="absolute left-3 top-3 inline-flex items-center gap-2 rounded-md bg-white/90 px-2 py-1 text-xs font-semibold text-slate-700 shadow-sm">
            <span
              className={`h-2 w-2 rounded-full ${badge[1]} ${status === 'live' ? 'animate-pulse' : ''}`}
            />
            {badge[0]}
          </span>
        )}

        <div className="absolute bottom-3 right-3 flex flex-wrap justify-end gap-2 text-[11px] font-medium">
          <span className="rounded-md bg-white/90 px-2 py-1 text-slate-700 shadow-sm">
            API latency {latency != null ? `${latency} ms` : '-'}
          </span>
          <span className="rounded-md bg-white/90 px-2 py-1 text-slate-700 shadow-sm">
            {total ?? 0} events logged
          </span>
        </div>
      </div>
    </section>
  );
}

function Kpi({ label, value, total, Icon, tone, active, loading, onClick, isTotal }) {
  const share = total ? ((value / total) * 100).toFixed(1) : '0.0';
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-2xl border bg-white p-4 text-left shadow-sm transition hover:border-slate-300 ${
        active ? 'border-indigo-500 ring-1 ring-indigo-500' : 'border-slate-200'
      }`}
    >
      <span className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          {label}
        </span>
        <span className={`grid h-9 w-9 place-items-center rounded-lg ${tone}`}>
          <Icon size={18} />
        </span>
      </span>
      {loading ? (
        <span className="mt-3 block h-9 w-24 animate-pulse rounded bg-slate-100" />
      ) : (
        <span className="mt-3 block text-3xl font-bold tracking-tight text-slate-800">
          {Number(value ?? 0).toLocaleString()}
        </span>
      )}
      <span className="mt-1 block text-xs text-slate-500">
        {isTotal ? 'All detected vehicles' : `${share}% of total`}
      </span>
    </button>
  );
}

export default function Dashboard({ data }) {
  const { summary, events, loading, latency, lastUpdated } = data;
  const [typeFilter, setTypeFilter] = useState(null);
  const toggle = (key) => setTypeFilter((cur) => (cur === key ? null : key));
  const total = summary.total_vehicles || 0;

  return (
    <div className="space-y-4 sm:space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Kpi
          isTotal
          label="Total Vehicles Detected"
          value={total}
          total={total}
          Icon={Layers}
          tone="bg-slate-100 text-slate-700"
          loading={loading}
          onClick={() => setTypeFilter(null)}
        />
        <Kpi
          label="Heavy Trucks"
          value={summary.trucks}
          total={total}
          Icon={Truck}
          tone="bg-amber-50 text-amber-600"
          loading={loading}
          active={typeFilter === 'truck'}
          onClick={() => toggle('truck')}
        />
        <Kpi
          label="Two-Wheelers"
          value={summary.motorcycles}
          total={total}
          Icon={Bike}
          tone="bg-emerald-50 text-emerald-600"
          loading={loading}
          active={typeFilter === 'motorcycle'}
          onClick={() => toggle('motorcycle')}
        />
        <Kpi
          label="Cars"
          value={summary.cars}
          total={total}
          Icon={Car}
          tone="bg-indigo-50 text-indigo-600"
          loading={loading}
          active={typeFilter === 'car'}
          onClick={() => toggle('car')}
        />
      </div>

      <LiveViewport latency={latency} lastUpdated={lastUpdated} total={total} />

      <DetectionsTable
        events={events}
        loading={loading}
        typeFilter={typeFilter}
        onClearFilter={() => setTypeFilter(null)}
      />

      <div>
        <h2 className="mb-3 text-lg font-semibold text-slate-800">
          Analytics Overview
        </h2>
        <Analytics events={events} />
      </div>
    </div>
  );
}
