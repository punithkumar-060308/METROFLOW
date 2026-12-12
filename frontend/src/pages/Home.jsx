import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchAnalyticsSummary, fetchLines } from "../services/api";
import StatCard from "../components/common/StatCard";

export default function Home() {
  const [summary, setSummary] = useState(null);
  const [lines, setLines] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([fetchAnalyticsSummary(), fetchLines()])
      .then(([sumData, lineData]) => {
        setSummary(sumData);
        setLines(lineData);
      })
      .catch((err) => setError(err?.message || "Failed to load network overview"));
  }, []);

  return (
    <div className="flex-1 flex flex-col gap-5">
      {error && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-800">
          {error}
        </div>
      )}

      <div className="flex-1 grid grid-cols-1 xl:grid-cols-12 gap-5 items-stretch">
        <div className="xl:col-span-7 flex flex-col gap-5">
          <section className="flex-1 flex flex-col justify-center rounded-2xl border border-slate-200 bg-gradient-to-br from-white via-white to-emerald-50/70 p-6 sm:p-8 shadow-xs">
            <div>
              <span className="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-xs font-semibold text-emerald-700">
                Bengaluru Namma Metro (BMRCL)
              </span>
              <h1 className="text-2xl sm:text-4xl font-bold text-slate-900 mt-4 tracking-tight">
                METROFLOW — Intelligent Metro Network Analysis &amp; Optimization
              </h1>
              <p className="text-slate-600 mt-3 text-sm sm:text-base leading-relaxed max-w-3xl">
                A data-driven decision-support platform combining real RTI hourly ridership,
                Namma Metro GTFS topology, graph routing (A* &amp; Dijkstra), machine learning
                demand forecasting, and MILP train frequency &amp; schedule optimization.
              </p>

              <div className="mt-6 flex flex-wrap gap-3">
                <Link
                  to="/route-planner"
                  className="px-4 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition shadow-xs"
                >
                  Open Passenger Route Planner
                </Link>
                <Link
                  to="/passenger"
                  className="px-4 py-2.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 border border-slate-300 font-medium text-sm transition"
                >
                  Explore Network Map
                </Link>
              </div>
            </div>
          </section>

          {summary && (
            <>
              <section className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <StatCard
                  label="Total Stations"
                  value={summary.total_stations}
                  subtext="GTFS parent stations"
                  accent="emerald"
                />
                <StatCard
                  label="Metro Corridors"
                  value={summary.total_lines}
                  subtext="Purple, Green, Yellow, Pink"
                  accent="sky"
                />
                <StatCard
                  label="Ridership Records"
                  value={summary.total_ridership_records.toLocaleString()}
                  subtext="Hourly RTI entries & exits"
                  accent="amber"
                />
                <StatCard
                  label="Network Peak Hour"
                  value={
                    summary.demand_summary?.peak_hour !== null
                      ? `${String(summary.demand_summary.peak_hour).padStart(2, "0")}:00`
                      : "N/A"
                  }
                  subtext="Highest average boardings"
                  accent="rose"
                />
              </section>

              {summary.high_demand_stations?.length > 0 && (
                <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
                  <div className="flex items-center justify-between mb-2.5">
                    <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Busiest Stations (Historical RTI Entries)
                    </h2>
                    <Link to="/stations" className="text-xs font-medium text-emerald-700 hover:underline">
                      View All Stations →
                    </Link>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-5 gap-2.5">
                    {summary.high_demand_stations.map((stn) => (
                      <div
                        key={stn.station_id}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2"
                      >
                        <div className="text-xs font-medium text-slate-900 truncate">
                          {stn.station_name}
                        </div>
                        <div className="text-xs font-mono font-semibold text-emerald-700 mt-0.5">
                          {stn.total_entries.toLocaleString()}
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}
        </div>

        <div className="xl:col-span-5 flex flex-col gap-5">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-900 mb-3">Metro Corridors</h2>
            <div className="space-y-2.5">
              {lines.map((line) => (
                <div
                  key={line.id}
                  className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <span
                      className="h-3.5 w-3.5 rounded-full shrink-0"
                      style={{ backgroundColor: line.color }}
                    />
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-slate-900">{line.name} Line</div>
                      <div className="text-xs text-slate-500 truncate">{line.description}</div>
                    </div>
                  </div>
                  <span className="text-xs font-mono text-slate-500 ml-3 shrink-0">
                    {line.line_code}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="flex-1 flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div>
              <h2 className="text-base font-semibold text-slate-900 mb-3">System Capabilities</h2>
              <ul className="space-y-3 text-sm text-slate-600">
                <li>• <strong className="text-slate-900">Multi-Criteria Routing:</strong> A* &amp; Dijkstra over 88 stations and 174 directed track segments.</li>
                <li>• <strong className="text-slate-900">Demand Analytics:</strong> Hourly, daily, weekday/weekend, and corridor-level RTI ridership analysis.</li>
                <li>• <strong className="text-slate-900">ML Forecasting:</strong> Chronologically validated Gradient Boosting, Random Forest, Linear &amp; Baseline models.</li>
                <li>• <strong className="text-slate-900">Congestion &amp; MILP Optimization:</strong> Load ratio estimation, optimal train frequencies, and slot-level departure schedules.</li>
              </ul>
            </div>

            <div className="mt-5 pt-4 border-t border-slate-200 flex flex-wrap gap-2">
              <Link
                to="/passenger"
                className="px-3 py-1.5 rounded-md bg-slate-100 hover:bg-slate-200 text-xs font-medium text-slate-700 transition"
              >
                Interactive Metro Map
              </Link>
              <Link
                to="/route-planner"
                className="px-3 py-1.5 rounded-md bg-slate-100 hover:bg-slate-200 text-xs font-medium text-slate-700 transition"
              >
                Route Planner
              </Link>
              <Link
                to="/stations"
                className="px-3 py-1.5 rounded-md bg-slate-100 hover:bg-slate-200 text-xs font-medium text-slate-700 transition"
              >
                Station Directory
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
