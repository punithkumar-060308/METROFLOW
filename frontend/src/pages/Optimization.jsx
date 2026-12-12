import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from "recharts";
import StatCard from "../components/common/StatCard";
import { fetchLines, runOptimization } from "../services/api";

export default function Optimization() {
  const [lines, setLines] = useState([]);
  const [lineId, setLineId] = useState("");
  const [scenarioName, setScenarioName] = useState("Peak Fleet Optimization");
  const [trainCapacity, setTrainCapacity] = useState(1200);
  const [targetLoadFactor, setTargetLoadFactor] = useState(0.75);
  const [maxTrains, setMaxTrains] = useState(24);
  const [minHeadway, setMinHeadway] = useState(4);
  const [maxHeadway, setMaxHeadway] = useState(20);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchLines().then((data) => {
      setLines(data);
      const purple = data.find((l) => l.line_code === "PURPLE") || data[0];
      if (purple) setLineId(String(purple.id));
    });
  }, []);

  async function handleRun(e) {
    e.preventDefault();
    if (!lineId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await runOptimization({
        line_id: Number(lineId),
        scenario_name: scenarioName,
        train_capacity: Number(trainCapacity),
        target_load_factor: Number(targetLoadFactor),
        max_available_trains: Number(maxTrains),
        min_headway_minutes: Number(minHeadway),
        max_headway_minutes: Number(maxHeadway),
        include_slot_schedule: true,
        slot_duration_minutes: 5,
      });
      setResult(res);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Optimization failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Train Frequency &amp; Schedule Optimization Center</h1>
        <p className="text-sm text-slate-500">
          MILP optimization of hourly train frequencies, headways, and discrete departure slots.
        </p>
      </div>

      <form
        onSubmit={handleRun}
        className="rounded-xl border border-slate-200 bg-white shadow-xs p-4 grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-7 gap-3 items-end"
      >
        <div>
          <label className="block text-xs text-slate-500 mb-1">Metro Line</label>
          <select
            value={lineId}
            onChange={(e) => setLineId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          >
            {lines.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Scenario Name</label>
          <input
            value={scenarioName}
            onChange={(e) => setScenarioName(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Capacity</label>
          <input
            type="number"
            value={trainCapacity}
            onChange={(e) => setTrainCapacity(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Load Factor</label>
          <input
            type="number"
            step="0.05"
            value={targetLoadFactor}
            onChange={(e) => setTargetLoadFactor(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Max Fleet</label>
          <input
            type="number"
            value={maxTrains}
            onChange={(e) => setMaxTrains(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Min/Max Headway</label>
          <div className="flex gap-1">
            <input
              type="number"
              value={minHeadway}
              onChange={(e) => setMinHeadway(e.target.value)}
              className="w-1/2 rounded-lg border border-slate-300 bg-slate-50 px-2 py-2 text-xs text-slate-900"
            />
            <input
              type="number"
              value={maxHeadway}
              onChange={(e) => setMaxHeadway(e.target.value)}
              className="w-1/2 rounded-lg border border-slate-300 bg-slate-50 px-2 py-2 text-xs text-slate-900"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-sky-600 hover:bg-sky-700 text-white font-semibold py-2 px-4 text-xs transition cursor-pointer"
        >
          {loading ? "Optimizing..." : "Run Optimization"}
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-50 p-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {result && (
        <>
          <div className="rounded-lg border border-sky-500/30 bg-sky-50 p-3 text-xs text-sky-200">
            {result.label} — Run #{result.run_id} saved for {result.line_name} Line.
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              label="Avg Wait (Baseline → Opt)"
              value={`${result.comparison.baseline.avg_waiting_time_minutes}m → ${result.comparison.optimized.avg_waiting_time_minutes}m`}
              subtext={`${result.comparison.improvements_pct.waiting_time_reduction_pct}% wait change`}
              accent="emerald"
            />
            <StatCard
              label="Total Train Trips"
              value={`${result.comparison.baseline.total_train_trips} → ${result.comparison.optimized.total_train_trips}`}
              subtext={`Operating cost change: ${result.comparison.improvements_pct.operating_cost_change_pct}%`}
              accent="sky"
            />
            <StatCard
              label="Scheduled Departures"
              value={result.schedule?.total_departures ?? "N/A"}
              subtext={`Realized headway: ${result.schedule?.realized_min_headway_minutes}–${result.schedule?.realized_max_headway_minutes} min`}
              accent="amber"
            />
            <StatCard
              label="Max Feasible Freq"
              value={`${result.constraints_applied.max_freq_per_hour} / hr`}
              subtext={`Round-trip cycle: ${result.constraints_applied.round_trip_minutes} min`}
              accent="rose"
            />
          </div>

          <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
            <h2 className="text-sm font-semibold text-slate-900 mb-4">
              Hourly Recommended Trains/Hour vs Formula Baseline
            </h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={result.hourly_recommendations}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="hour" stroke="#475569" fontSize={11} />
                  <YAxis stroke="#475569" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#ffffff", borderColor: "#cbd5e1", color: "#0f172a" }} />
                  <Legend />
                  <Bar dataKey="formula_trains_per_hour" name="Formula Baseline" fill="#64748b" />
                  <Bar dataKey="recommended_trains_per_hour" name="MILP Optimized" fill="#38bdf8" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
