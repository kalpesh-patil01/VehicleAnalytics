import { BarChart3, LayoutDashboard, ScanLine, Settings, Video, X } from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', Icon: LayoutDashboard },
  { id: 'feeds', label: 'Live Feeds', Icon: Video },
  { id: 'analytics', label: 'Analytics', Icon: BarChart3 },
  { id: 'settings', label: 'Settings', Icon: Settings },
];

export default function Sidebar({ active, onChange, open, onClose, online = true }) {
  return (
    <>
      {/* Backdrop (mobile only) */}
      <div
        onClick={onClose}
        aria-hidden="true"
        className={`fixed inset-0 z-30 bg-slate-900/30 backdrop-blur-sm transition-opacity lg:hidden ${
          open ? 'opacity-100' : 'pointer-events-none opacity-0'
        }`}
      />

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-slate-100 transition-transform duration-300 lg:static lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Header: icon on the far left, brand in the right corner */}
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-4">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-white text-indigo-600 shadow-sm ring-1 ring-slate-200">
            <ScanLine size={20} />
          </span>

          <div className="flex items-center gap-2">
            <span className="text-lg font-bold tracking-tight text-slate-800">
              Vexel
            </span>
            <span className="rounded-md bg-indigo-100 px-1.5 py-0.5 text-[10px] font-semibold text-indigo-700">
              AI
            </span>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close menu"
              className="ml-1 rounded-md p-1 text-slate-500 hover:bg-slate-200 lg:hidden"
            >
              <X size={18} />
            </button>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3" aria-label="Main navigation">
          {NAV_ITEMS.map(({ id, label, Icon }) => {
            const isActive = active === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => {
                  onChange(id);
                  onClose();
                }}
                aria-current={isActive ? 'page' : undefined}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? 'bg-white text-indigo-600 shadow-sm ring-1 ring-slate-200'
                    : 'text-slate-600 hover:bg-slate-200/70 hover:text-slate-900'
                }`}
              >
                <Icon size={18} />
                {label}
              </button>
            );
          })}
        </nav>

        <div className="m-3 rounded-xl bg-white p-3 ring-1 ring-slate-200">
          <div className="flex items-center gap-2 text-sm font-medium text-slate-700">
            <span
              className={`h-2 w-2 rounded-full ${online ? 'animate-pulse bg-emerald-500' : 'bg-rose-500'}`}
            />
            {online ? 'Backend connected' : 'Backend offline'}
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {online ? 'Receiving live data' : 'Check the Django server'}
          </p>
        </div>
      </aside>
    </>
  );
}
