import { useEffect, useState } from "react";
import { fetchStations } from "../services/api";

export default function Stations() {
  const [stations, setStations] = useState([]);
  const [search, setSearch] = useState("");
  const [onlyInterchanges, setOnlyInterchanges] = useState(false);

  useEffect(() => {
    fetchStations().then(setStations).catch(() => {});
  }, []);

  const filtered = stations.filter((s) => {
    const matchesText =
      s.name.toLowerCase().includes(search.toLowerCase()) ||
      s.station_code.toLowerCase().includes(search.toLowerCase());
    return matchesText && (!onlyInterchanges || s.is_interchange);
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Namma Metro Stations ({filtered.length})</h1>
          <p className="text-sm text-slate-500">
            Canonical station directory from GTFS coordinates and BMRCL RTI station codes.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter stations..."
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900"
          />
          <label className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={onlyInterchanges}
              onChange={(e) => setOnlyInterchanges(e.target.checked)}
              className="rounded border-slate-300"
            />
            Interchanges only
          </label>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Station Name</th>
                <th className="px-4 py-3">Coordinates</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">RTI Ridership</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {filtered.map((s) => (
                <tr key={s.id} className="hover:bg-slate-100/40">
                  <td className="px-4 py-2.5 font-mono text-xs text-emerald-700">{s.station_code}</td>
                  <td className="px-4 py-2.5 font-medium text-slate-900">{s.name}</td>
                  <td className="px-4 py-2.5 text-xs text-slate-500 font-mono">
                    {s.latitude.toFixed(4)}, {s.longitude.toFixed(4)}
                  </td>
                  <td className="px-4 py-2.5 text-xs">
                    {s.is_interchange ? (
                      <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800">
                        Interchange
                      </span>
                    ) : (
                      <span className="text-slate-500">Standard</span>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-xs">
                    {s.has_rti_code ? (
                      <span className="text-emerald-700">Available</span>
                    ) : (
                      <span className="text-slate-500">GTFS-only</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
