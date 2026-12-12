import { useEffect, useState } from "react";
import { fetchOptimizationRuns, fetchProvenanceReport } from "../services/api";

export default function Reports() {
  const [provenance, setProvenance] = useState(null);
  const [runs, setRuns] = useState([]);

  useEffect(() => {
    Promise.all([fetchProvenanceReport(), fetchOptimizationRuns()])
      .then(([prov, optRuns]) => {
        setProvenance(prov);
        setRuns(optRuns);
      })
      .catch(() => {});
  }, []);

  function exportRunsCsv() {
    if (!runs.length) return;
    const header = "id,scenario_name,status,objective_value,created_at\n";
    const rows = runs
      .map(
        (r) =>
          `${r.id},"${r.scenario_name.replace(/"/g, '""')}",${r.status},${r.objective_value ?? ""},${r.created_at}`
      )
      .join("\n");
    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "metroflow_optimization_runs.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reports, Provenance &amp; Model Evaluation</h1>
          <p className="text-sm text-slate-500">
            Dataset audit trail, SHA-256 checksums, ML validation metrics, and CSV exports.
          </p>
        </div>
        <button
          onClick={exportRunsCsv}
          disabled={!runs.length}
          className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold text-xs transition cursor-pointer"
        >
          Export Optimization Runs CSV
        </button>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
        <h2 className="text-sm font-semibold text-slate-900 mb-3">Dataset Provenance Records</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-500 uppercase border-b border-slate-200">
              <tr>
                <th className="py-2 px-3">Source</th>
                <th className="py-2 px-3">File</th>
                <th className="py-2 px-3">License</th>
                <th className="py-2 px-3">SHA-256 (prefix)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {(provenance?.data_sources || []).map((ds) => (
                <tr key={ds.id}>
                  <td className="py-2 px-3 text-slate-900">{ds.source_name}</td>
                  <td className="py-2 px-3 font-mono text-slate-700">{ds.file_name}</td>
                  <td className="py-2 px-3 text-slate-500">{ds.license}</td>
                  <td className="py-2 px-3 font-mono text-emerald-700">{ds.checksum.slice(0, 16)}...</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
        <h2 className="text-sm font-semibold text-slate-900 mb-3">Saved Optimization Runs ({runs.length})</h2>
        <div className="space-y-2">
          {runs.slice(0, 10).map((r) => (
            <div
              key={r.id}
              className="flex items-center justify-between text-xs rounded bg-slate-50 px-3 py-2"
            >
              <span className="text-slate-800">
                #{r.id} {r.scenario_name}
              </span>
              <span className="font-mono text-sky-700">
                Obj: {r.objective_value ?? "N/A"} · {r.status}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
