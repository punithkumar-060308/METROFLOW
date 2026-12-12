import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from "recharts";
import { fetchDemandAnalytics, fetchLines, fetchStations } from "../services/api";

export default function DemandAnalytics() {
  const [data, setData] = useState(null);
  const [stations, setStations] = useState([]);
  const [lines, setLines] = useState([]);
  const [stationId, setStationId] = useState("");
  const [lineId, setLineId] = useState("");
  const [dayType, setDayType] = useState("all");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    Promise.all([fetchStations(), fetchLines()]).then(([s, l]) => {
      setStations(s);
      setLines(l);
    });
  }, []);

  useEffect(() => {
    setLoading(true);
    const params = { day_type: dayType };
    if (stationId) params.station_id = Number(stationId);
    if (lineId) params.line_id = Number(lineId);
    fetchDemandAnalytics(params)
      .then(setData)
      .finally(() => setLoading(false));
  }, [stationId, lineId, dayType]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Passenger Demand Analytics</h1>
          <p className="text-sm text-slate-500">
            Historical BMRCL RTI hourly &amp; daily ridership patterns (Aug–Sep 2025).
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <select
            value={lineId}
            onChange={(e) => setLineId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value="">All Lines</option>
            {lines.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name} Line
              </option>
            ))}
          </select>

          <select
            value={stationId}
            onChange={(e) => setStationId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value="">All Stations</option>
            {stations.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>

          <select
            value={dayType}
            onChange={(e) => setDayType(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value="all">All Days</option>
            <option value="weekday">Weekdays</option>
            <option value="weekend">Weekends</option>
          </select>
        </div>
      </div>

      {loading && <p className="text-sm text-slate-500">Loading analytics...</p>}

      {data && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
              <h2 className="text-sm font-semibold text-slate-900 mb-4">Hourly Profile (Entries vs Exits)</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.hourly_profile}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="hour" stroke="#475569" fontSize={11} />
                    <YAxis stroke="#475569" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: "#ffffff", borderColor: "#cbd5e1", color: "#0f172a" }} />
                    <Legend />
                    <Bar dataKey="avg_entries" name="Avg Entries" fill="#10b981" />
                    <Bar dataKey="avg_exits" name="Avg Exits" fill="#38bdf8" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
              <h2 className="text-sm font-semibold text-slate-900 mb-4">Daily Ridership Trend</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.daily_demand}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" stroke="#475569" fontSize={10} />
                    <YAxis stroke="#475569" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: "#ffffff", borderColor: "#cbd5e1", color: "#0f172a" }} />
                    <Legend />
                    <Line type="monotone" dataKey="entries" name="Entries" stroke="#10b981" dot={false} />
                    <Line type="monotone" dataKey="exits" name="Exits" stroke="#f59e0b" dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
              <h2 className="text-sm font-semibold text-slate-900 mb-3">Corridor Demand Attribution</h2>
              <div className="space-y-2">
                {data.corridor_demand.map((c) => (
                  <div
                    key={c.line_id}
                    className="flex items-center justify-between text-xs rounded bg-slate-50 px-3 py-2.5"
                  >
                    <div className="flex items-center gap-2">
                      <span className="h-3 w-3 rounded-full" style={{ backgroundColor: c.color }} />
                      <span className="text-slate-900 font-medium">{c.line_name} Line</span>
                    </div>
                    <span className="font-mono text-emerald-700">
                      {c.attributed_entries.toLocaleString()} entries
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
              <h2 className="text-sm font-semibold text-slate-900 mb-3">Weekday vs Weekend</h2>
              <div className="grid grid-cols-2 gap-4">
                {["weekday", "weekend"].map((k) => {
                  const item = data.weekday_vs_weekend?.[k];
                  return (
                    <div key={k} className="rounded-lg bg-slate-50 p-4 border border-slate-200">
                      <p className="text-xs uppercase text-slate-500 font-semibold">{k}</p>
                      <p className="text-xl font-bold text-slate-900 mt-1">
                        {Math.round(item?.avg_daily_entries || 0).toLocaleString()}
                      </p>
                      <p className="text-xs text-slate-500 mt-1">
                        Avg daily entries ({item?.days_count || 0} days)
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
