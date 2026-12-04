import { useCallback, useEffect, useRef, useState } from 'react';

import { getAnalyticsSummary, getVehicleEvents } from '../services/api';

// Works with a plain array and with DRF pagination ({ results: [...] })
const toList = (data) => (Array.isArray(data) ? data : (data?.results ?? []));

// Field names are read defensively. If your serializer uses other keys,
// change them here once and every component follows.
export const normalizeEvent = (e, i) => ({
  key: e.id ?? i,
  trackId: e.track_id ?? e.id ?? '-',
  type: String(e.vehicle_type ?? '').toLowerCase(),
  color: e.color ?? e.vehicle_color ?? '-',
  event: e.event_type ?? e.event ?? 'line_crossing',
  time: e.event_timestamp ? new Date(e.event_timestamp) : null,
});

export default function useDashboardData(autoRefresh, intervalMs) {
  const [summary, setSummary] = useState({});
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [lastUpdated, setLastUpdated] = useState(null);
  const [latency, setLatency] = useState(null);

  const inFlight = useRef(false);

  const refresh = useCallback(async () => {
    if (inFlight.current) return;
    inFlight.current = true;
    setRefreshing(true);
    const started = performance.now();

    try {
      const [summaryData, eventData] = await Promise.all([
        getAnalyticsSummary(),
        getVehicleEvents(),
      ]);
      setSummary(summaryData);
      setEvents(toList(eventData).map(normalizeEvent));
      setLatency(Math.round(performance.now() - started));
      setLastUpdated(new Date());
      setError('');
    } catch (err) {
      console.error('Dashboard API error:', err);
      setError(
        'Unable to connect to the backend. Check that the Django server is running.',
      );
    } finally {
      inFlight.current = false;
      setRefreshing(false);
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const timer = setInterval(refresh, intervalMs);
    return () => clearInterval(timer);
  }, [autoRefresh, intervalMs, refresh]);

  return { summary, events, loading, refreshing, error, lastUpdated, latency, refresh };
}
