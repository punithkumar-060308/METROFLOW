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
import {
  compareScenarios,
  createScenario,
  deleteScenario,
  fetchLines,
  fetchScenarioDetail,
  fetchScenarios,
  runScenario,
} from "../services/api";

export default function ScenarioLab() {
  const [lines, setLines] = useState([]);
  const [scenarios, setScenarios] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [comparison, setComparison] = useState([]);
  const [activeOutput, setActiveOutput] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [form, setForm] = useState({
    scenario_name: "Morning Peak +25% Demand",
    line_id: "",
    time_period: "morning_peak",
    demand_source: "historical",
    demand_multiplier: 1.25,
    available_fleet: 22,
    train_capacity: 1200,
    target_load_factor: 0.75,
    min_headway: 4,
    max_headway: 20,
  });

  async function refreshScenarios() {
    const list = await fetchScenarios();
    setScenarios(list);
  }

  useEffect(() => {
    Promise.all([fetchLines(), fetchScenarios()])
      .then(([lineData, scenList]) => {
        setLines(lineData);
        setScenarios(scenList);
        const purple = lineData.find((l) => l.line_code === "PURPLE") || lineData[0];
        if (purple) setForm((prev) => ({ ...prev, line_id: String(purple.id) }));
      })
      .catch(() => {});
  }, []);

  async function handleRunScenario(e) {
    e.preventDefault();
    if (!form.line_id) return;
    setLoading(true);
    setError(null);
    try {
      const created = await createScenario({
        ...form,
        line_id: Number(form.line_id),
        demand_multiplier: Number(form.demand_multiplier),
        available_fleet: Number(form.available_fleet),
        train_capacity: Number(form.train_capacity),
        target_load_factor: Number(form.target_load_factor),
        min_headway: Number(form.min_headway),
        max_headway: Number(form.max_headway),
      });
      const executed = await runScenario(created.id);
      setActiveOutput(executed);
      await refreshScenarios();
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Scenario execution failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleOpenScenario(id) {
    const detail = await fetchScenarioDetail(id);
    if (detail?.latest_result) {
      setActiveOutput({ scenario: detail.scenario, result: detail.latest_result });
    }
  }

  async function handleCompare() {
    if (selectedIds.length < 1) return;
    const res = await compareScenarios(selectedIds);
    setComparison(res.scenarios || []);
  }

  async function handleDelete(id) {
    await deleteScenario(id);
    setSelectedIds((prev) => prev.filter((x) => x !== id));
    await refreshScenarios();
  }

  function toggleSelect(id) {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  }

  const res = activeOutput?.result;
  const hourly = res?.result_metadata?.hourly_recommendations || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">What-if Scenario Lab</h1>
        <p className="text-sm text-slate-500">
          Explore alternative demand, fleet, and headway conditions using the existing MILP optimization engines.
        </p>
      </div>

      <form
        onSubmit={handleRunScenario}
        className="rounded-xl border border-slate-200 bg-white shadow-xs p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end"
      >
        <div>
          <label className="block text-xs text-slate-500 mb-1">Scenario Name</label>
          <input
            value={form.scenario_name}
            onChange={(e) => setForm({ ...form, scenario_name: e.target.value })}
            required
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Metro Line</label>
          <select
            value={form.line_id}
            onChange={(e) => setForm({ ...form, line_id: e.target.value })}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          >
            {lines.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name} Line
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Time Period</label>
          <select
            value={form.time_period}
            onChange={(e) => setForm({ ...form, time_period: e.target.value })}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          >
            <option value="full_day">Full Day (05–23)</option>
            <option value="morning_peak">Morning Peak (07–11)</option>
            <option value="midday">Midday (11–16)</option>
            <option value="evening_peak">Evening Peak (17–21)</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Demand Source</label>
          <select
            value={form.demand_source}
            onChange={(e) => setForm({ ...form, demand_source: e.target.value })}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          >
            <option value="historical">Historical RTI</option>
            <option value="forecast">ML Forecast</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">
            Demand Multiplier: {form.demand_multiplier}x
          </label>
          <input
            type="range"
            min="0.5"
            max="2.0"
            step="0.05"
            value={form.demand_multiplier}
            onChange={(e) => setForm({ ...form, demand_multiplier: Number(e.target.value) })}
            className="w-full"
          />
        </div>

        <div>
          <label className="block text-xs text-slate-500 mb-1">Available Fleet</label>
          <input
            type="number"
            min="2"
            max="100"
            value={form.available_fleet}
            onChange={(e) => setForm({ ...form, available_fleet: Number(e.target.value) })}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Train Capacity</label>
          <input
            type="number"
            min="300"
            max="3000"
            value={form.train_capacity}
            onChange={(e) => setForm({ ...form, train_capacity: Number(e.target.value) })}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-2 text-xs text-slate-900"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">
            Target Load Factor: {form.target_load_factor}
          </label>
          <input
            type="range"
            min="0.4"
            max="1.0"
            step="0.05"
            value={form.target_load_factor}
            onChange={(e) => setForm({ ...form, target_load_factor: Number(e.target.value) })}
            className="w-full"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-500 mb-1">Min / Max Headway (min)</label>
          <div className="flex gap-1.5">
            <input
              type="number"
              value={form.min_headway}
              onChange={(e) => setForm({ ...form, min_headway: Number(e.target.value) })}
              className="w-1/2 rounded-lg border border-slate-300 bg-slate-50 px-2 py-2 text-xs text-slate-900"
            />
            <input
              type="number"
              value={form.max_headway}
              onChange={(e) => setForm({ ...form, max_headway: Number(e.target.value) })}
              className="w-1/2 rounded-lg border border-slate-300 bg-slate-50 px-2 py-2 text-xs text-slate-900"
            />
          </div>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold py-2 px-4 text-xs cursor-pointer"
        >
          {loading ? "Running..." : "Run & Save Scenario"}
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-50 p-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      {res && (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <StatCard
              label="Freq (Base → Opt)"
              value={`${res.baseline_frequency} → ${res.optimized_frequency}/h`}
              accent="emerald"
            />
            <StatCard
              label="Headway (Base → Opt)"
              value={`${res.baseline_headway} → ${res.optimized_headway}m`}
              accent="sky"
            />
            <StatCard
              label="Est. Wait Time"
              value={`${res.estimated_waiting_time} min`}
              accent="amber"
            />
            <StatCard
              label="Est. Load Ratio"
              value={`${(res.estimated_load_ratio * 100).toFixed(1)}%`}
              accent="rose"
            />
            <StatCard label="Fleet Required" value={res.fleet_requirement} accent="sky" />
            <StatCard
              label="Feasibility"
              value={res.feasibility_status}
              subtext="Cost: Unavailable"
              accent="emerald"
            />
          </div>

          <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
            <h2 className="text-sm font-semibold text-slate-900 mb-4">
              Scenario Hourly Frequency vs Baseline Formula ({activeOutput.scenario?.scenario_name})
            </h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={hourly}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="hour" stroke="#475569" fontSize={11} />
                  <YAxis stroke="#475569" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#ffffff", borderColor: "#cbd5e1", color: "#0f172a" }} />
                  <Legend />
                  <Bar dataKey="formula_trains_per_hour" name="Formula Baseline" fill="#64748b" />
                  <Bar dataKey="recommended_trains_per_hour" name="MILP Optimized" fill="#10b981" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}

      <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-slate-900">Saved Scenario History ({scenarios.length})</h2>
          <button
            type="button"
            onClick={handleCompare}
            disabled={selectedIds.length === 0}
            className="px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-700 disabled:opacity-40 text-white font-semibold text-xs cursor-pointer"
          >
            Compare Selected ({selectedIds.length})
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-500 uppercase border-b border-slate-200">
              <tr>
                <th className="py-2 px-3">Compare</th>
                <th className="py-2 px-3">Name</th>
                <th className="py-2 px-3">Line</th>
                <th className="py-2 px-3">Demand</th>
                <th className="py-2 px-3">Fleet / Cap</th>
                <th className="py-2 px-3">Status</th>
                <th className="py-2 px-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {scenarios.map((s) => (
                <tr key={s.id} className="hover:bg-slate-100/30">
                  <td className="py-2 px-3">
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(s.id)}
                      onChange={() => toggleSelect(s.id)}
                    />
                  </td>
                  <td className="py-2 px-3 text-slate-900 font-medium">{s.scenario_name}</td>
                  <td className="py-2 px-3 text-slate-700">{s.line_name}</td>
                  <td className="py-2 px-3 font-mono text-emerald-700">
                    {s.demand_source} ({s.demand_multiplier}x)
                  </td>
                  <td className="py-2 px-3 text-slate-700">
                    {s.available_fleet} trains / {s.train_capacity}
                  </td>
                  <td className="py-2 px-3 text-sky-700">{s.status}</td>
                  <td className="py-2 px-3 flex gap-2">
                    <button
                      type="button"
                      onClick={() => handleOpenScenario(s.id)}
                      className="text-emerald-700 hover:underline cursor-pointer"
                    >
                      Open
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(s.id)}
                      className="text-rose-700 hover:underline cursor-pointer"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {comparison.length > 0 && (
          <div className="pt-4 border-t border-slate-200">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
              Side-by-Side Scenario Comparison
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500 uppercase">
                  <tr>
                    <th className="py-2 px-3">Scenario</th>
                    <th className="py-2 px-3">Opt Freq</th>
                    <th className="py-2 px-3">Opt Headway</th>
                    <th className="py-2 px-3">Est. Wait</th>
                    <th className="py-2 px-3">Est. Load Ratio</th>
                    <th className="py-2 px-3">Fleet Req</th>
                    <th className="py-2 px-3">Operating Cost</th>
                    <th className="py-2 px-3">Feasibility</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {comparison.map((c) => (
                    <tr key={c.scenario_id}>
                      <td className="py-2 px-3 text-slate-900 font-medium">{c.scenario_name}</td>
                      <td className="py-2 px-3 font-mono text-emerald-700">{c.optimized_frequency}/h</td>
                      <td className="py-2 px-3 font-mono text-sky-700">{c.optimized_headway} min</td>
                      <td className="py-2 px-3">{c.estimated_waiting_time} min</td>
                      <td className="py-2 px-3">{(c.estimated_load_ratio * 100).toFixed(1)}%</td>
                      <td className="py-2 px-3">{c.fleet_requirement}</td>
                      <td className="py-2 px-3 text-slate-500">{c.operating_cost}</td>
                      <td className="py-2 px-3 text-emerald-700">{c.feasibility_status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
