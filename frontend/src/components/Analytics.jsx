import { useMemo } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const tooltipStyle = {
  borderRadius: 12,
  border: '1px solid #e2e8f0',
  boxShadow: '0 4px 12px rgba(15,23,42,0.08)',
  fontSize: 12,
};

const tick = { fontSize: 11, fill: '#64748b' };

function ChartCard({ title, subtitle, badge, children }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-slate-800">{title}</h3>
          <p className="text-xs text-slate-500">{subtitle}</p>
        </div>
        {badge && (
          <span className="rounded-md bg-indigo-50 px-2 py-1 text-xs font-medium text-indigo-700">
            {badge}
          </span>
        )}
      </div>
      <div className="h-72 w-full">{children}</div>
    </section>
  );
}

export default function Analytics({ events = [] }) {
  // Count the real events by hour of day (00-23) and vehicle type
  const data = useMemo(() => {
    const hours = Array.from({ length: 24 }, (_, h) => ({
      hour: `${String(h).padStart(2, '0')}:00`,
      Cars: 0,
      Trucks: 0,
      Bikes: 0,
      Buses: 0,
      Total: 0,
    }));
    const keys = { car: 'Cars', truck: 'Trucks', motorcycle: 'Bikes', bus: 'Buses' };

    events.forEach((e) => {
      if (!e.time) return;
      const slot = hours[e.time.getHours()];
      if (keys[e.type]) slot[keys[e.type]] += 1;
      slot.Total += 1;
    });
    return hours;
  }, [events]);

  const peak = data.reduce((a, b) => (b.Total > a.Total ? b : a), data[0]);
  const empty = events.length === 0;

  if (empty) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
        No detection events yet. Charts will appear once the backend saves events.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
      <ChartCard
        title="Hourly Vehicle Traffic Volume"
        subtitle="Detected events per hour of day, grouped by vehicle type"
        badge={`${events.length} events`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 4, right: 4, left: -16, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="hour" interval={3} tick={tick} tickLine={false} />
            <YAxis
              allowDecimals={false}
              tick={tick}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip contentStyle={tooltipStyle} cursor={{ fill: '#f1f5f9' }} />
            <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
            <Bar dataKey="Cars" fill="#6366f1" radius={[3, 3, 0, 0]} />
            <Bar dataKey="Trucks" fill="#f59e0b" radius={[3, 3, 0, 0]} />
            <Bar dataKey="Bikes" fill="#10b981" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard
        title="Peak Traffic Trend"
        subtitle="Total detections across the 24-hour cycle"
        badge={`Peak ${peak.hour} · ${peak.Total} vehicles`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 4, right: 4, left: -16, bottom: 0 }}>
            <defs>
              <linearGradient id="totalFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#6366f1" stopOpacity={0.35} />
                <stop offset="100%" stopColor="#6366f1" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="hour" interval={3} tick={tick} tickLine={false} />
            <YAxis
              allowDecimals={false}
              tick={tick}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip contentStyle={tooltipStyle} />
            <Area
              type="monotone"
              dataKey="Total"
              stroke="#6366f1"
              strokeWidth={2}
              fill="url(#totalFill)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </ChartCard>
    </div>
  );
}
