import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Legend,
} from "recharts";
import { fetchPredictionOverview, fetchStationPredictions, fetchStations } from "../services/api";

export default function Predictions() {
  const [overview, setOverview] = useState(null);
  const [stations, setStations] = useState([]);
  const [stationId, setStationId] = useState("");
  const [horizon, setHorizon] = useState(24);
  const [forecastData, setForecastData] = useState(null);

  useEffect(() => {
    Promise.all([fetchPredictionOverview(), fetchStations()]).then(([ov, stns]) => {
      setOverview(ov);
      const rtiStations = stns.filter((s) => s.has_rti_code);
      setStations(rtiStations);
      if (rtiStations.length > 0) {
        const kgwa = rtiStations.find((s) => s.station_code === "KGWA") || rtiStations[0];
        setStationId(String(kgwa.id));
      }
    });
  }, []);

  useEffect(() => {
    if (!stationId) return;
    fetchStationPredictions(Number(stationId), horizon).then(setForecastData).catch(() => {});
  }, [stationId, horizon]);

  const chartData = [
    ...(forecastData?.recent_actuals || []).map((a) => ({
      time: a.timestamp.slice(11, 16),
      actual: a.entries,
      predicted: null,
    })),
    ...(forecastData?.forecasts || []).map((f) => ({
      time: f.forecast_timestamp.slice(11, 16),
      actual: null,
      predicted: f.predicted_demand,
    })),
  ];

  const metricsMap = overview?.metadata?.metrics_by_model || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">ML Demand Prediction</h1>
          <p className="text-sm text-slate-500">
            Chronologically validated hourly passenger demand forecasts.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <select
            value={stationId}
            onChange={(e) => setStationId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            {stations.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} ({s.station_code})
              </option>
            ))}
          </select>

          <select
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value={12}>12 Hours</option>
            <option value={24}>24 Hours</option>
            <option value={48}>48 Hours</option>
          </select>
        </div>
      </div>

      {forecastData && (
        <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-slate-900">
              Recent Actuals vs Forecasted Entries — {forecastData.station_name}
            </h2>
            <span className="text-xs px-2 py-0.5 rounded bg-sky-100 text-sky-700 font-mono">
              Model: {overview?.metadata?.best_model_name}
            </span>
          </div>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="time" stroke="#475569" fontSize={11} />
                <YAxis stroke="#475569" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#ffffff", borderColor: "#cbd5e1", color: "#0f172a" }} />
                <Legend />
                <Line type="monotone" dataKey="actual" name="Actual Entries" stroke="#10b981" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="predicted" name="Forecasted (Estimated)" stroke="#38bdf8" strokeDasharray="4 4" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
        <h2 className="text-sm font-semibold text-slate-900 mb-3">
          Chronological Model Evaluation (Held-out Test Split)
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-500 border-b border-slate-200 uppercase">
              <tr>
                <th className="py-2 px-3">Model</th>
                <th className="py-2 px-3">MAE</th>
                <th className="py-2 px-3">RMSE</th>
                <th className="py-2 px-3">R²</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {Object.entries(metricsMap).map(([name, m]) => (
                <tr key={name} className={name === overview?.metadata?.best_model_name ? "bg-emerald-50" : ""}>
                  <td className="py-2 px-3 font-mono text-slate-900">{name}</td>
                  <td className="py-2 px-3 text-slate-700">{m.mae}</td>
                  <td className="py-2 px-3 text-slate-700">{m.rmse}</td>
                  <td className="py-2 px-3 text-emerald-700 font-semibold">{m.r2}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {overview?.metadata?.limitations && (
          <p className="text-xs text-amber-800/90 mt-3">{overview.metadata.limitations}</p>
        )}
      </div>
    </div>
  );
}
