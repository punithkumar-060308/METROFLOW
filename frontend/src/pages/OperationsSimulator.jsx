import { useEffect, useRef, useState } from "react";
import StatCard from "../components/common/StatCard";
import MetroMap from "../components/maps/MetroMap";
import {
  fetchNetwork,
  fetchSimulationStatus,
  fetchStations,
  pauseSimulation,
  resetSimulation,
  resumeSimulation,
  startSimulation,
  triggerStationDisruption,
  triggerTrainDelay,
} from "../services/api";

export default function OperationsSimulator() {
  const [network, setNetwork] = useState(null);
  const [stations, setStations] = useState([]);
  const [simState, setSimState] = useState(null);
  const [selectedTrainId, setSelectedTrainId] = useState(null);
  const [speed, setSpeed] = useState(2.0);
  const [delayMinutes, setDelayMinutes] = useState(5);
  const [disruptStationId, setDisruptStationId] = useState("");
  const [error, setError] = useState(null);
  const pollingRef = useRef(false);

  useEffect(() => {
    Promise.all([fetchNetwork(), fetchStations(), fetchSimulationStatus(false)])
      .then(([net, stns, st]) => {
        setNetwork(net);
        setStations(stns);
        if (stns.length > 0) setDisruptStationId(String(stns[0].id));
        if (st?.session) {
          setSimState(st);
          if (st.trains?.length > 0) setSelectedTrainId(st.trains[0].id);
        }
      })
      .catch((err) => setError(err?.response?.data?.detail || err?.message));
  }, []);

  useEffect(() => {
    if (simState?.session?.status !== "running") return undefined;
    const timer = setInterval(() => {
      if (pollingRef.current) return;
      pollingRef.current = true;
      fetchSimulationStatus(true)
        .then((data) => {
          if (data?.session) {
            setSimState(data);
            setError(null);
          }
        })
        .catch((err) => {
          setError(err?.response?.data?.detail || err?.message || "Simulation tick failed");
        })
        .finally(() => {
          pollingRef.current = false;
        });
    }, 1800);
    return () => clearInterval(timer);
  }, [simState?.session?.status]);

  async function handleStart() {
    setError(null);
    try {
      const data = await startSimulation({
        session_name: "Namma Metro Operations Simulation",
        simulation_speed: Number(speed),
        trains_per_line: 4,
      });
      setSimState(data);
      if (data.trains?.length > 0) setSelectedTrainId(data.trains[0].id);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Failed to start simulation");
    }
  }

  async function handlePause() {
    setError(null);
    try {
      const data = await pauseSimulation();
      setSimState(data);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Failed to pause simulation");
    }
  }

  async function handleResume() {
    setError(null);
    try {
      const data = await resumeSimulation();
      setSimState(data);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Failed to resume simulation");
    }
  }

  async function handleReset() {
    setError(null);
    try {
      const data = await resetSimulation();
      setSimState(data);
      if (data.trains?.length > 0) setSelectedTrainId(data.trains[0].id);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Failed to reset simulation");
    }
  }

  async function handleDelay() {
    if (!selectedTrainId) return;
    setError(null);
    try {
      const res = await triggerTrainDelay(selectedTrainId, Number(delayMinutes));
      if (res?.state) setSimState(res.state);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Failed to apply delay");
    }
  }

  async function handleDisruption() {
    if (!disruptStationId) return;
    setError(null);
    try {
      const res = await triggerStationDisruption(Number(disruptStationId), "Simulated station stoppage");
      if (res?.state) setSimState(res.state);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || "Failed to trigger disruption");
    }
  }

  const trains = simState?.trains || [];
  const selectedTrain = trains.find((t) => t.id === selectedTrainId) || trains[0] || null;
  const kpis = simState?.kpis || {
    active_trains: 0,
    running_trains: 0,
    delayed_trains: 0,
    disrupted_services: 0,
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Live Metro Operations Simulator</h1>
          <p className="text-sm text-slate-500">
            Simulated train movement, delay propagation, and estimated load monitoring across 88 stations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={speed}
            onChange={(e) => setSpeed(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
          >
            <option value={1}>Speed: 1x</option>
            <option value={2}>Speed: 2x</option>
            <option value={5}>Speed: 5x</option>
            <option value={10}>Speed: 10x</option>
          </select>
          <button
            type="button"
            onClick={handleStart}
            className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs cursor-pointer"
          >
            Start Simulation
          </button>
          {simState?.session?.status === "running" ? (
            <button
              type="button"
              onClick={handlePause}
              className="px-3.5 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-900 font-semibold text-xs cursor-pointer"
            >
              Pause
            </button>
          ) : (
            <button
              type="button"
              onClick={handleResume}
              disabled={!simState?.session}
              className="px-3.5 py-2 rounded-lg bg-sky-600 hover:bg-sky-700 disabled:opacity-40 text-white font-semibold text-xs cursor-pointer"
            >
              Resume
            </button>
          )}
          <button
            type="button"
            onClick={handleReset}
            disabled={!simState?.session}
            className="px-3.5 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 disabled:opacity-40 text-slate-900 border border-slate-300 text-xs cursor-pointer"
          >
            Reset
          </button>
        </div>
      </div>

      <div className="rounded-lg border border-amber-500/30 bg-amber-50 p-3 text-xs text-amber-900">
        {simState?.disclaimer ||
          "SIMULATED OPERATIONS: Train positions, delays, and passenger loads are simulated from GTFS topology and historical RTI demand averages — not live BMRCL telemetry."}
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-50 p-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard label="Active Simulated Trains" value={kpis.active_trains} accent="sky" />
        <StatCard label="Running / At Station" value={kpis.running_trains} accent="emerald" />
        <StatCard label="Delayed Trains" value={kpis.delayed_trains} accent="amber" />
        <StatCard label="Disrupted Services" value={kpis.disrupted_services} accent="rose" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8">
          <MetroMap
            network={network}
            trains={trains}
            blockedStationIds={simState?.session?.blocked_station_ids || []}
            selectedTrainId={selectedTrain?.id}
            onSelectTrain={(t) => setSelectedTrainId(t.id)}
            heightClass="h-[480px]"
          />
        </div>

        <div className="lg:col-span-4 space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Selected Simulated Train</h2>
            {selectedTrain ? (
              <div className="text-xs space-y-2">
                <div className="flex justify-between">
                  <span className="text-slate-500">Train Code</span>
                  <span className="font-mono font-bold text-slate-900">{selectedTrain.train_code}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Line / Direction</span>
                  <span className="text-slate-800">
                    {selectedTrain.line_code} ({selectedTrain.direction})
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Status</span>
                  <span className="font-semibold text-emerald-700">{selectedTrain.status}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Current Station</span>
                  <span className="text-slate-900">{selectedTrain.current_station_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Next Station</span>
                  <span className="text-slate-900">{selectedTrain.next_station_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Delay</span>
                  <span className="text-amber-700">{selectedTrain.delay_minutes} min</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Est. Load (Simulated)</span>
                  <span className="text-sky-700 font-mono">
                    {selectedTrain.estimated_passenger_load} / {selectedTrain.capacity} ({selectedTrain.load_level})
                  </span>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Start simulation and click a train marker.</p>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Inject Simulated Delay / Disruption</h2>
            <div className="flex gap-2">
              <select
                value={delayMinutes}
                onChange={(e) => setDelayMinutes(Number(e.target.value))}
                className="flex-1 rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-900"
              >
                <option value={5}>+5 min delay</option>
                <option value={10}>+10 min delay</option>
                <option value={15}>+15 min delay</option>
              </select>
              <button
                type="button"
                onClick={handleDelay}
                disabled={!selectedTrain}
                className="px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-40 text-slate-900 font-semibold text-xs cursor-pointer"
              >
                Delay Train
              </button>
            </div>

            <div className="flex gap-2">
              <select
                value={disruptStationId}
                onChange={(e) => setDisruptStationId(e.target.value)}
                className="flex-1 rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs text-slate-900"
              >
                {stations.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={handleDisruption}
                disabled={!simState?.session}
                className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 disabled:opacity-40 text-white font-semibold text-xs cursor-pointer"
              >
                Disrupt Station
              </button>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white shadow-xs p-4">
            <h2 className="text-sm font-semibold text-slate-900 mb-2">Disruption &amp; Event Log</h2>
            <div className="space-y-1.5 max-h-40 overflow-y-auto text-xs">
              {(simState?.events || []).map((ev) => (
                <div key={ev.id} className="rounded bg-slate-50 px-2.5 py-1.5 text-slate-700">
                  <span className="uppercase font-mono text-[10px] text-sky-700 mr-1.5">
                    [{ev.event_type}]
                  </span>
                  {ev.description}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
