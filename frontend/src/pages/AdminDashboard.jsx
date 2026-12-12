import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import StatCard from "../components/common/StatCard";
import MetroMap from "../components/maps/MetroMap";
import { fetchAnalyticsSummary, fetchNetwork } from "../services/api";

export default function AdminDashboard() {
  const [summary, setSummary] = useState(null);
  const [network, setNetwork] = useState(null);

  useEffect(() => {
    Promise.all([fetchAnalyticsSummary(), fetchNetwork()])
      .then(([sumData, netData]) => {
        setSummary(sumData);
        setNetwork(netData);
      })
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Administration Control Center</h1>
          <p className="text-sm text-slate-500">
            Network-wide KPIs, top demand stations, and recent optimization runs.
          </p>
        </div>
        <Link
          to="/optimization"
          className="px-4 py-2 rounded-lg bg-sky-600 hover:bg-sky-700 text-white font-semibold text-sm transition"
        >
          Run Frequency Optimizer
        </Link>
      </div>

      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard label="Total Stations" value={summary.total_stations} accent="emerald" />
          <StatCard label="Metro Lines" value={summary.total_lines} accent="sky" />
          <StatCard
            label="Total Historical Entries"
            value={(summary.demand_summary?.total_entries || 0).toLocaleString()}
            subtext="Aug–Sep 2025 RTI records"
            accent="amber"
          />
          <StatCard
            label="Avg Daily Entries"
            value={Math.round(summary.demand_summary?.avg_daily_entries || 0).toLocaleString()}
            subtext={`Peak hour: ${String(summary.demand_summary?.peak_hour ?? 0).padStart(2, "0")}:00`}
            accent="rose"
          />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <MetroMap network={network} heightClass="h-[420px]" />
        </div>

        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
            <h2 className="text-sm font-semibold text-slate-900 mb-3">Top High-Demand Stations</h2>
            <div className="space-y-2">
              {(summary?.high_demand_stations || []).map((s) => (
                <div
                  key={s.station_id}
                  className="flex items-center justify-between text-xs rounded bg-slate-50 px-3 py-2"
                >
                  <span className="text-slate-800 truncate mr-2">{s.station_name}</span>
                  <span className="font-mono text-emerald-700">
                    {s.total_entries.toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
            <h2 className="text-sm font-semibold text-slate-900 mb-3">Latest Optimization Runs</h2>
            {(summary?.latest_optimization_runs || []).length === 0 ? (
              <p className="text-xs text-slate-500">No optimization runs recorded yet.</p>
            ) : (
              <div className="space-y-2">
                {summary.latest_optimization_runs.map((run) => (
                  <div
                    key={run.id}
                    className="flex items-center justify-between text-xs rounded bg-slate-50 px-3 py-2"
                  >
                    <span className="text-slate-800 truncate mr-2">
                      #{run.id} {run.scenario_name}
                    </span>
                    <span className="text-sky-700 font-mono">{run.status}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
