import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import MetroMap from "../components/maps/MetroMap";
import {
  fetchCongestionReport,
  fetchNetwork,
  fetchStationDetail,
  fetchStations,
} from "../services/api";

export default function PassengerDashboard() {
  const [network, setNetwork] = useState(null);
  const [stations, setStations] = useState([]);
  const [congestion, setCongestion] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [search, setSearch] = useState("");
  const [selectedStation, setSelectedStation] = useState(null);

  useEffect(() => {
    Promise.all([fetchNetwork(), fetchStations(), fetchCongestionReport()])
      .then(([netData, stnData, congData]) => {
        setNetwork(netData);
        setStations(stnData);
        setAlerts(congData.alerts || []);
        setCongestion(congData.station_congestion || []);
      })
      .catch(() => {});
  }, []);

  async function handleSelectStation(stn) {
    setSelectedStation(stn);
    try {
      const detail = await fetchStationDetail(stn.id);
      setSelectedStation(detail);
    } catch {
      // Keep basic station object if detail fetch fails
    }
  }

  const filtered = stations.filter(
    (s) =>
      s.name.toLowerCase().includes(search.toLowerCase()) ||
      s.station_code.toLowerCase().includes(search.toLowerCase())
  );

  const displayedCongestion = alerts.length > 0 ? alerts.slice(0, 6) : congestion.slice(0, 5);

  return (
    <div className="flex-1 flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Passenger Platform</h1>
          <p className="text-sm text-slate-600">
            Click any station on the right to locate it on the map, inspect lines, and plan a route.
          </p>
        </div>
        <Link
          to="/route-planner"
          className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-sm transition shadow-xs"
        >
          Plan a Journey
        </Link>
      </div>

      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch">
        <div className="lg:col-span-8 flex flex-col">
          <MetroMap
            network={network}
            highlightedStationIds={selectedStation ? [selectedStation.id] : []}
            focusStation={selectedStation}
            heightClass="flex-1 min-h-[520px]"
          />
        </div>

        <div className="lg:col-span-4 flex flex-col gap-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs flex-1 flex flex-col">
            <h2 className="text-sm font-semibold text-slate-900 mb-2">
              Quick Station Lookup ({filtered.length})
            </h2>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search station name or code..."
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:border-emerald-600"
            />
            <div className="mt-3 space-y-1.5 max-h-60 overflow-y-auto pr-1">
              {filtered.map((s) => {
                const isSelected = selectedStation?.id === s.id;
                return (
                  <button
                    key={s.id}
                    type="button"
                    onClick={() => handleSelectStation(s)}
                    className={`w-full text-left flex items-center justify-between rounded-md px-3 py-2 text-xs transition cursor-pointer ${
                      isSelected
                        ? "bg-emerald-50 border border-emerald-300 text-emerald-900 font-semibold"
                        : "bg-slate-50 hover:bg-slate-100 text-slate-700 border border-transparent"
                    }`}
                  >
                    <span className="truncate mr-2">{s.name}</span>
                    <span className="font-mono text-emerald-700 shrink-0">{s.station_code}</span>
                  </button>
                );
              })}
            </div>

            {selectedStation && (
              <div className="mt-4 pt-3 border-t border-slate-200 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-semibold text-slate-900">{selectedStation.name}</span>
                  <span className="text-xs font-mono font-semibold text-emerald-700">
                    {selectedStation.station_code}
                  </span>
                </div>
                {selectedStation.lines?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {selectedStation.lines.map((line) => (
                      <span
                        key={line.id}
                        className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-slate-100 border border-slate-200 text-[11px] text-slate-800"
                      >
                        <span
                          className="h-2 w-2 rounded-full"
                          style={{ backgroundColor: line.color }}
                        />
                        {line.name}
                      </span>
                    ))}
                  </div>
                )}
                <Link
                  to={`/route-planner?source=${selectedStation.id}`}
                  className="inline-block mt-1 text-xs font-semibold text-emerald-700 hover:underline"
                >
                  Plan route from {selectedStation.name} →
                </Link>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <h2 className="text-sm font-semibold text-slate-900 mb-1">
              Estimated Peak Load Indicators
            </h2>
            <p className="text-[11px] text-slate-500 mb-3">
              Prototype estimates based on historical RTI hourly averages.
            </p>
            <div className="space-y-1.5 max-h-44 overflow-y-auto">
              {displayedCongestion.map((a) => (
                <div
                  key={a.station_id}
                  className="flex items-center justify-between text-xs rounded bg-slate-50 border border-slate-100 px-2.5 py-1.5"
                >
                  <span className="text-slate-700 truncate mr-2">{a.station_name}</span>
                  <span
                    className={`px-2 py-0.5 rounded font-medium shrink-0 ${
                      a.congestion_level === "Critical" || a.congestion_level === "High"
                        ? "bg-amber-100 text-amber-800"
                        : "bg-emerald-100 text-emerald-800"
                    }`}
                  >
                    {a.congestion_level} ({(a.estimated_load_ratio * 100).toFixed(0)}%)
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
