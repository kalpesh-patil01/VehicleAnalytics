
import { useState } from 'react';
import { Menu, RefreshCw } from 'lucide-react';

import Sidebar from './components/Sidebar';
import Dashboard, { LiveViewport } from './components/Dashboard';
import Analytics from './components/Analytics';
import useDashboardData from './hooks/useDashboardData';

const TITLES = {
  dashboard: 'Dashboard',
  feeds: 'Live Feeds',
  analytics: 'Analytics',
  settings: 'Settings',
};

const INTERVALS = [
  { label: '2 seconds', ms: 2000 },
  { label: '5 seconds', ms: 5000 },
  { label: '10 seconds', ms: 10000 },
  { label: '30 seconds', ms: 30000 },
];

function Settings({ autoRefresh, setAutoRefresh, intervalMs, setIntervalMs }) {
  return (
    <section className="max-w-2xl space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div>
        <h2 className="text-base font-semibold text-slate-800">Data Refresh</h2>
        <p className="text-xs text-slate-500">
          How often the dashboard reloads data from the backend
        </p>
      </div>

      <label className="flex items-center justify-between rounded-lg bg-slate-50 px-4 py-3 text-sm font-medium text-slate-700">
        Auto-refresh
        <input
          type="checkbox"
          checked={autoRefresh}
          onChange={(e) => setAutoRefresh(e.target.checked)}
          className="h-4 w-4 accent-indigo-600"
        />
      </label>

      <label className="flex items-center justify-between text-sm font-medium text-slate-700">
        Refresh every
        <select
          value={intervalMs}
          disabled={!autoRefresh}
          onChange={(e) => setIntervalMs(Number(e.target.value))}
          className="rounded-lg border border-slate-200 bg-white px-3 py-2 disabled:opacity-50"
        >
          {INTERVALS.map((o) => (
            <option key={o.ms} value={o.ms}>
              {o.label}
            </option>
          ))}
        </select>
      </label>

      <p className="text-xs text-slate-500">
        API: <code>{import.meta.env.VITE_API_BASE_URL}</code>
      </p>
    </section>
  );
}

export default function App() {
  const [tab, setTab] = useState('dashboard');
  const [menuOpen, setMenuOpen] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [intervalMs, setIntervalMs] = useState(5000);

  const data = useDashboardData(autoRefresh, intervalMs);
  const online = !data.error;

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50 text-slate-800">
      <Sidebar
        active={tab}
        onChange={setTab}
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        online={online}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMenuOpen(true)}
              aria-label="Open menu"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu size={20} />
            </button>
            <h1 className="text-lg font-semibold tracking-tight">{TITLES[tab]}</h1>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-600 sm:inline-flex">
              <span
                className={`h-2 w-2 rounded-full ${online ? 'animate-pulse bg-emerald-500' : 'bg-rose-500'}`}
              />
              {online ? 'Live Stream Active' : 'Backend offline'}
            </span>
            <button
              type="button"
              onClick={data.refresh}
              disabled={data.refreshing}
              className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-3 py-2 text-sm font-semibold text-white disabled:opacity-70"
            >
              <RefreshCw size={15} className={data.refreshing ? 'animate-spin' : ''} />
              <span className="hidden sm:inline">
                {data.refreshing ? 'Refreshing...' : 'Refresh now'}
              </span>
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 sm:p-6">
          <div className="mx-auto max-w-7xl space-y-4">
            {data.error && (
              <p
                role="alert"
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
              >
                <span>
                  {data.error}
                  {data.lastUpdated && ' Showing the last data that loaded.'}
                </span>
                <button
                  type="button"
                  onClick={data.refresh}
                  className="font-semibold underline"
                >
                  Try again
                </button>
              </p>
            )}

            {tab === 'dashboard' && <Dashboard data={data} />}
            {tab === 'feeds' && (
              <LiveViewport
                latency={data.latency}
                lastUpdated={data.lastUpdated}
                total={data.summary.total_vehicles}
              />
            )}
            {tab === 'analytics' && <Analytics events={data.events} />}
            {tab === 'settings' && (
              <Settings
                autoRefresh={autoRefresh}
                setAutoRefresh={setAutoRefresh}
                intervalMs={intervalMs}
                setIntervalMs={setIntervalMs}
              />
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
