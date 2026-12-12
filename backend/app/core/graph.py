"""NetworkX graph construction and adjacency helpers for METROFLOW."""

import networkx as nx

from app.core.network import MetroNetwork, TrackEdge


class MetroGraph:
    """Graph wrapper around MetroNetwork using NetworkX MultiDiGraph."""

    def __init__(
        self,
        network: MetroNetwork,
        blocked_edges: set[tuple[int, int]] | None = None,
    ) -> None:
        self.network = network
        self.blocked_edges = blocked_edges or set()
        self.graph = self._build_graph()

    def _build_graph(self) -> nx.MultiDiGraph:
        g = nx.MultiDiGraph()
        for station in self.network.stations.values():
            g.add_node(
                station.id,
                station_code=station.station_code,
                name=station.name,
                latitude=station.latitude,
                longitude=station.longitude,
                is_interchange=station.is_interchange,
            )

        for edge in self.network.edges:
            if (edge.from_station_id, edge.to_station_id) in self.blocked_edges:
                continue
            g.add_edge(
                edge.from_station_id,
                edge.to_station_id,
                key=edge.line_id,
                line_id=edge.line_id,
                line_code=edge.line_code,
                distance_km=edge.distance_km,
                travel_time_minutes=edge.travel_time_minutes,
                is_interchange=edge.is_interchange,
            )
        return g

    def neighbors(self, station_id: int) -> list[TrackEdge]:
        """Return outgoing TrackEdges from station_id."""
        if station_id not in self.graph:
            return []
        result: list[TrackEdge] = []
        for _, neighbor_id, data in self.graph.out_edges(station_id, data=True):
            result.append(
                TrackEdge(
                    from_station_id=station_id,
                    to_station_id=neighbor_id,
                    line_id=data["line_id"],
                    line_code=data["line_code"],
                    distance_km=data["distance_km"],
                    travel_time_minutes=data["travel_time_minutes"],
                    is_interchange=data["is_interchange"],
                )
            )
        return result
