import { useEffect, useState } from "react";
import { fetchCongestionReport } from "../services/api";

const LEVEL_STYLES = {
  Low: "bg-emerald-100 text-emerald-700",
  Moderate: "bg-sky-100 text-sky-700",
  High: "bg-amber-100 text-amber-800",
  Critical: "bg-rose-100 text-rose-700",
};

export default function Congestion() {
  const [report, setReport] = useState(null);
  const [hour, setHour] = useState("");
  const [capacity, setCapacity] = useState(1200);

  useEffect(() => {
    const params = { train_capacity: capacity };
    if (hour !== "") params.hour = Number(hour);
    fetchCongestionReport(params).then(setReport).catch(() => {});
  }, [hour, capacity]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Congestion Detection Engine</h1>
          <p className="text-sm text-slate-500">
            Estimated station and segment load ratios based on capacity &amp; headway assumptions.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <select
            value={hour}
            onChange={(e) => setHour(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value="">Peak Hour per Station</option>
            {Array.from({ length: 19 }, (_, i) => i + 5).map((h) => (
              <option key={h} value={h}>
                {String(h).padStart(2, "0")}:00
              </option>
            ))}
          </select>

          <select
            value={capacity}
            onChange={(e) => setCapacity(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value={900}>Train Capacity: 900</option>
            <option value={1200}>Train Capacity: 1200 (Default)</option>
            <option value={1500}>Train Capacity: 1500</option>
          </select>
        </div>
      </div>

      {report && (
        <>
          <div className="rounded-lg border border-amber-500/30 bg-amber-50 p-3 text-xs text-amber-900">
            {report.disclaimer}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white shadow-xs overflow-hidden">
            <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900">
                Station Load Ratio Estimates (Top 25)
              </h2>
              <span className="text-xs text-slate-500">
                Alerts (High/Critical): {report.alerts?.length || 0}
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
                  <tr>
                    <th className="py-2.5 px-4">Station</th>
                    <th className="py-2.5 px-4">Hour</th>
                    <th className="py-2.5 px-4">Measured Avg Entries</th>
                    <th className="py-2.5 px-4">Est. Directional Load</th>
                    <th className="py-2.5 px-4">Hourly Capacity</th>
                    <th className="py-2.5 px-4">Est. Load Ratio</th>
                    <th className="py-2.5 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {(report.station_congestion || []).slice(0, 25).map((s) => (
                    <tr key={s.station_id} className="hover:bg-slate-100/30">
                      <td className="py-2 px-4 text-slate-900 font-medium">{s.station_name}</td>
                      <td className="py-2 px-4 font-mono text-slate-700">{String(s.hour).padStart(2, "0")}:00</td>
                      <td className="py-2 px-4 text-slate-700">{s.measured_avg_entries}</td>
                      <td className="py-2 px-4 text-slate-700">{s.estimated_passenger_load}</td>
                      <td className="py-2 px-4 text-slate-500">{s.usable_hourly_capacity}</td>
                      <td className="py-2 px-4 font-mono text-slate-900">
                        {(s.estimated_load_ratio * 100).toFixed(1)}%
                      </td>
                      <td className="py-2 px-4">
                        <span className={`px-2 py-0.5 rounded font-medium ${LEVEL_STYLES[s.congestion_level] || ""}`}>
                          {s.congestion_level}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
