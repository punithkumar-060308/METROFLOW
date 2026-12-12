import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import MetroMap from "../components/maps/MetroMap";
import { fetchNetwork, fetchRoutePlan, fetchStations } from "../services/api";

export default function RoutePlanner() {
  const [searchParams] = useSearchParams();
  const [stations, setStations] = useState([]);
  const [network, setNetwork] = useState(null);
  const [sourceId, setSourceId] = useState("");
  const [destId, setDestId] = useState("");
  const [algorithm, setAlgorithm] = useState("astar");
  const [routeData, setRouteData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([fetchStations(), fetchNetwork()])
      .then(([stnData, netData]) => {
        setStations(stnData);
        setNetwork(netData);
        if (stnData.length >= 2) {
          const preSource = searchParams.get("source");
          const idn =
            (preSource && stnData.find((s) => String(s.id) === preSource)) ||
            stnData.find((s) => s.station_code === "IDN") ||
            stnData[0];
          const jyn = stnData.find((s) => s.station_code === "JYN") || stnData[1];
          setSourceId(String(idn.id));
          setDestId(String(jyn.id));
        }
      })
      .catch((err) => setError(err?.message || "Failed to load stations"));
  }, []);

  async function handlePlanRoute(e) {
    e.preventDefault();
    if (!sourceId || !destId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRoutePlan({
        source: Number(sourceId),
        destination: Number(destId),
        algorithm,
      });
      setRouteData(data);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Route calculation failed");
    } finally {
      setLoading(false);
    }
  }

  const recommended = routeData?.recommended;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Metro Route Planner</h1>
        <p className="text-sm text-slate-500">
          Calculate optimal and alternative journeys using backend A* and Dijkstra routing.
        </p>
      </div>

      <form
        onSubmit={handlePlanRoute}
        className="rounded-xl border border-slate-200 bg-white shadow-xs p-4 grid grid-cols-1 sm:grid-cols-4 gap-4 items-end"
      >
        <div>
          <label className="block text-xs font-medium text-slate-500 mb-1">Origin Station</label>
          <select
            value={sourceId}
            onChange={(e) => setSourceId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900"
          >
            {stations.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} ({s.station_code})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-500 mb-1">Destination Station</label>
          <select
            value={destId}
            onChange={(e) => setDestId(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900"
          >
            {stations.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} ({s.station_code})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-500 mb-1">Algorithm</label>
          <select
            value={algorithm}
            onChange={(e) => setAlgorithm(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900"
          >
            <option value="astar">A* Search</option>
            <option value="dijkstra">Dijkstra</option>
          </select>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white font-semibold py-2 px-4 text-sm transition cursor-pointer"
        >
          {loading ? "Calculating..." : "Find Best Route"}
        </button>
      </form>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-50 p-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-4">
          {recommended ? (
            <div className="rounded-xl border border-emerald-500/30 bg-white shadow-xs p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-slate-900">Recommended Route</h2>
                <span className="text-xs font-mono uppercase px-2 py-0.5 rounded bg-emerald-100 text-emerald-700">
                  {recommended.algorithm}
                </span>
              </div>

              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-xs text-slate-500">Est. Journey</div>
                  <div className="text-lg font-bold text-emerald-700">
                    {(recommended.total_travel_time_minutes + recommended.total_waiting_time_minutes).toFixed(1)} min
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-xs text-slate-500">Interchanges</div>
                  <div className="text-lg font-bold text-amber-700">{recommended.interchange_count}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3">
                  <div className="text-xs text-slate-500">Distance</div>
                  <div className="text-lg font-bold text-sky-700">{recommended.total_distance_km} km</div>
                </div>
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                  Station-by-Station Journey ({recommended.station_names.length} stops)
                </h3>
                <div className="max-h-64 overflow-y-auto space-y-1.5 pr-1">
                  {recommended.steps.map((step, idx) => (
                    <div
                      key={`${step.from_station_id}-${step.to_station_id}-${idx}`}
                      className="flex items-center justify-between text-xs rounded-md bg-slate-50 px-3 py-2 border border-slate-200"
                    >
                      <div>
                        <span className="text-slate-800 font-medium">{step.from_station_name}</span>
                        <span className="text-slate-500 mx-1.5">→</span>
                        <span className="text-slate-800 font-medium">{step.to_station_name}</span>
                        {step.is_transfer && (
                          <span className="ml-2 px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px]">
                            Transfer to {step.line_code}
                          </span>
                        )}
                      </div>
                      <span className="text-slate-500 font-mono">
                        {step.line_code} · {step.travel_time_minutes}m
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {routeData.alternatives?.length > 0 && (
                <div className="pt-2 border-t border-slate-200">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                    Alternative Routes ({routeData.alternatives.length})
                  </h3>
                  {routeData.alternatives.map((alt, i) => (
                    <div key={i} className="text-xs text-slate-700 bg-slate-50 rounded p-2.5 mb-1.5">
                      Alt {i + 1}: {alt.station_names.length} stations ·{" "}
                      {(alt.total_travel_time_minutes + alt.total_waiting_time_minutes).toFixed(1)} min ·{" "}
                      {alt.interchange_count} interchange(s) · {alt.total_distance_km} km
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-6 text-sm text-slate-500">
              Select an origin and destination station and click <strong>Find Best Route</strong>.
            </div>
          )}
        </div>

        <MetroMap
          network={network}
          highlightedStationIds={recommended?.station_ids || []}
          heightClass="h-[460px]"
        />
      </div>
    </div>
  );
}
