import { useEffect } from "react";
import "leaflet/dist/leaflet.css";
import { MapContainer, TileLayer, CircleMarker, Polyline, Popup, useMap } from "react-leaflet";

const BENGALURU_CENTER = [12.9716, 77.5946];

function MapViewportController({ focusStation }) {
  const map = useMap();
  useEffect(() => {
    if (focusStation?.latitude && focusStation?.longitude) {
      map.flyTo([focusStation.latitude, focusStation.longitude], 14, { duration: 0.7 });
    }
  }, [focusStation, map]);
  return null;
}

export default function MetroMap({
  network,
  highlightedStationIds = [],
  focusStation = null,
  trains = [],
  blockedStationIds = [],
  selectedTrainId = null,
  onSelectTrain = null,
  heightClass = "h-[440px]",
}) {
  if (!network || !network.stations?.length) {
    return (
      <div className={`${heightClass} rounded-xl border border-slate-800 bg-slate-900/50 flex items-center justify-center text-sm text-slate-400`}>
        Loading metro network map...
      </div>
    );
  }

  const stationById = new Map(network.stations.map((s) => [s.id, s]));
  const highlightedSet = new Set(highlightedStationIds);
  const blockedSet = new Set(blockedStationIds);

  const highlightedCoords = highlightedStationIds
    .map((id) => stationById.get(id))
    .filter(Boolean)
    .map((s) => [s.latitude, s.longitude]);

  return (
    <div className={`${heightClass} rounded-xl overflow-hidden border border-slate-800 relative z-10`}>
      <MapContainer
        center={BENGALURU_CENTER}
        zoom={12}
        scrollWheelZoom={true}
        className="h-full w-full"
      >
        <MapViewportController focusStation={focusStation} />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {network.lines.map((line) => {
          const coords = (line.station_ids || [])
            .map((id) => stationById.get(id))
            .filter(Boolean)
            .map((s) => [s.latitude, s.longitude]);
          if (coords.length < 2) return null;
          return (
            <Polyline
              key={line.id}
              positions={coords}
              pathOptions={{
                color: line.color || "#38bdf8",
                weight: highlightedCoords.length > 0 ? 3 : 4,
                opacity: highlightedCoords.length > 0 ? 0.45 : 0.85,
              }}
            />
          );
        })}

        {highlightedCoords.length >= 2 && (
          <Polyline
            positions={highlightedCoords}
            pathOptions={{ color: "#34d399", weight: 6, opacity: 0.95 }}
          />
        )}

        {network.stations.map((stn) => {
          const isHighlighted = highlightedSet.has(stn.id);
          const isBlocked = blockedSet.has(stn.id);
          return (
            <CircleMarker
              key={stn.id}
              center={[stn.latitude, stn.longitude]}
              radius={isBlocked ? 8 : isHighlighted ? 7 : stn.is_interchange ? 6 : 4}
              pathOptions={{
                color: isBlocked
                  ? "#f43f5e"
                  : isHighlighted
                  ? "#34d399"
                  : stn.is_interchange
                  ? "#f59e0b"
                  : "#e2e8f0",
                fillColor: isBlocked
                  ? "#e11d48"
                  : isHighlighted
                  ? "#10b981"
                  : stn.is_interchange
                  ? "#fbbf24"
                  : "#1e293b",
                fillOpacity: 0.95,
                weight: isBlocked || isHighlighted || stn.is_interchange ? 2 : 1,
              }}
            >
              <Popup>
                <div className="text-xs text-slate-900">
                  <div className="font-semibold">{stn.name}</div>
                  <div>Code: {stn.station_code}</div>
                  {isBlocked && <div className="text-rose-600 font-semibold">Simulated Disruption</div>}
                  {stn.is_interchange && (
                    <div className="text-amber-700 font-medium">Interchange Station</div>
                  )}
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

        {trains.map((train) => {
          const isSelected = train.id === selectedTrainId;
          const statusColor =
            train.status === "Disrupted"
              ? "#f43f5e"
              : train.status === "Delayed"
              ? "#f59e0b"
              : "#ffffff";
          return (
            <CircleMarker
              key={`train-${train.id}`}
              center={[train.latitude, train.longitude]}
              radius={isSelected ? 10 : 7}
              eventHandlers={{
                click: () => {
                  if (onSelectTrain) onSelectTrain(train);
                },
              }}
              pathOptions={{
                color: statusColor,
                fillColor: train.line_color || "#38bdf8",
                fillOpacity: 1,
                weight: isSelected ? 3 : 2,
              }}
            >
              <Popup>
                <div className="text-xs text-slate-900">
                  <div className="font-bold">{train.train_code} ({train.line_code})</div>
                  <div>Status: {train.status} (Simulated)</div>
                  <div>Current: {train.current_station_name}</div>
                  <div>Next: {train.next_station_name}</div>
                  <div>Est. Load: {train.estimated_passenger_load}/{train.capacity}</div>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>
    </div>
  );
}
