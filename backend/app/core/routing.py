"""Route planning algorithms (Dijkstra and A*) using the Strategy Pattern."""

import heapq
import math
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.graph import MetroGraph
from app.core.network import TrackEdge
from app.utils.exceptions import InvalidRouteError, InvalidStationError


@dataclass(frozen=True)
class RouteCriteriaWeights:
    """Configurable weights for C = w1*T + w2*W + w3*X + w4*D."""

    w1_travel_time: float = 1.0
    w2_waiting_time: float = 1.0
    w3_interchange_penalty: float = 6.0
    w4_distance: float = 0.2
    default_transfer_wait_minutes: float = 4.0


@dataclass(frozen=True)
class RouteStep:
    """Single station-to-station hop in a calculated route."""

    from_station_id: int
    from_station_name: str
    to_station_id: int
    to_station_name: str
    line_id: int
    line_code: str
    travel_time_minutes: float
    distance_km: float
    is_transfer: bool


@dataclass(frozen=True)
class RouteResult:
    """Complete computed route with metrics and step-by-step path."""

    algorithm: str
    source_station_id: int
    destination_station_id: int
    station_ids: list[int]
    station_names: list[str]
    steps: list[RouteStep]
    total_travel_time_minutes: float
    total_waiting_time_minutes: float
    total_distance_km: float
    interchange_count: int
    total_cost: float


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class RoutingStrategy(ABC):
    """Abstract base class for metro route-finding strategies."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Algorithm identifier."""

    @abstractmethod
    def find_route(
        self,
        metro_graph: MetroGraph,
        source_id: int,
        destination_id: int,
        weights: RouteCriteriaWeights | None = None,
    ) -> RouteResult:
        """Compute optimal route from source_id to destination_id."""


class _LineAwareSearchBase(RoutingStrategy):
    """Shared state-space search over (station_id, active_line_id) with optional heuristic."""

    def _heuristic(
        self,
        metro_graph: MetroGraph,
        station_id: int,
        destination_id: int,
        weights: RouteCriteriaWeights,
    ) -> float:
        return 0.0

    def find_route(
        self,
        metro_graph: MetroGraph,
        source_id: int,
        destination_id: int,
        weights: RouteCriteriaWeights | None = None,
    ) -> RouteResult:
        w = weights or RouteCriteriaWeights()
        network = metro_graph.network
        if source_id not in network.stations:
            raise InvalidStationError(f"Invalid source station ID: {source_id}")
        if destination_id not in network.stations:
            raise InvalidStationError(f"Invalid destination station ID: {destination_id}")
        if source_id == destination_id:
            stn = network.get_station(source_id)
            return RouteResult(
                algorithm=self.name,
                source_station_id=source_id,
                destination_station_id=destination_id,
                station_ids=[source_id],
                station_names=[stn.name],
                steps=[],
                total_travel_time_minutes=0.0,
                total_waiting_time_minutes=0.0,
                total_distance_km=0.0,
                interchange_count=0,
                total_cost=0.0,
            )

        # Priority queue entries: (f_score, g_score, station_id, active_line_id)
        start_state = (source_id, None)
        g_scores: dict[tuple[int, int | None], float] = {start_state: 0.0}
        came_from: dict[tuple[int, int | None], tuple[tuple[int, int | None], TrackEdge, bool]] = {}

        counter = 0
        pq: list[tuple[float, int, int, int | None]] = [
            (self._heuristic(metro_graph, source_id, destination_id, w), counter, source_id, None)
        ]

        best_end_state: tuple[int, int | None] | None = None

        while pq:
            _, _, current_station, current_line = heapq.heappop(pq)
            current_state = (current_station, current_line)

            if current_station == destination_id:
                best_end_state = current_state
                break

            current_g = g_scores.get(current_state, float("inf"))

            for edge in metro_graph.neighbors(current_station):
                is_transfer = current_line is not None and edge.line_id != current_line
                wait_time = w.default_transfer_wait_minutes if is_transfer else 0.0
                interchange_flag = 1.0 if is_transfer else 0.0

                step_cost = (
                    w.w1_travel_time * edge.travel_time_minutes
                    + w.w2_waiting_time * wait_time
                    + w.w3_interchange_penalty * interchange_flag
                    + w.w4_distance * edge.distance_km
                )
                next_state = (edge.to_station_id, edge.line_id)
                tentative_g = current_g + step_cost

                if tentative_g < g_scores.get(next_state, float("inf")):
                    g_scores[next_state] = tentative_g
                    came_from[next_state] = (current_state, edge, is_transfer)
                    counter += 1
                    f_score = tentative_g + self._heuristic(
                        metro_graph, edge.to_station_id, destination_id, w
                    )
                    heapq.heappush(pq, (f_score, counter, edge.to_station_id, edge.line_id))

        if best_end_state is None:
            raise InvalidRouteError(
                f"No valid route found from station {source_id} to {destination_id}"
            )

        # Reconstruct path
        edges_with_transfer: list[tuple[TrackEdge, bool]] = []
        cursor = best_end_state
        while cursor in came_from:
            prev_state, edge, is_transfer = came_from[cursor]
            edges_with_transfer.append((edge, is_transfer))
            cursor = prev_state
        edges_with_transfer.reverse()

        steps: list[RouteStep] = []
        station_ids = [source_id]
        total_travel = 0.0
        total_wait = 0.0
        total_dist = 0.0
        interchanges = 0

        for edge, is_transfer in edges_with_transfer:
            from_stn = network.get_station(edge.from_station_id)
            to_stn = network.get_station(edge.to_station_id)
            steps.append(
                RouteStep(
                    from_station_id=edge.from_station_id,
                    from_station_name=from_stn.name,
                    to_station_id=edge.to_station_id,
                    to_station_name=to_stn.name,
                    line_id=edge.line_id,
                    line_code=edge.line_code,
                    travel_time_minutes=edge.travel_time_minutes,
                    distance_km=edge.distance_km,
                    is_transfer=is_transfer,
                )
            )
            station_ids.append(edge.to_station_id)
            total_travel += edge.travel_time_minutes
            total_dist += edge.distance_km
            if is_transfer:
                interchanges += 1
                total_wait += w.default_transfer_wait_minutes

        return RouteResult(
            algorithm=self.name,
            source_station_id=source_id,
            destination_station_id=destination_id,
            station_ids=station_ids,
            station_names=[network.get_station(sid).name for sid in station_ids],
            steps=steps,
            total_travel_time_minutes=round(total_travel, 2),
            total_waiting_time_minutes=round(total_wait, 2),
            total_distance_km=round(total_dist, 3),
            interchange_count=interchanges,
            total_cost=round(g_scores[best_end_state], 3),
        )


class DijkstraRoutingStrategy(_LineAwareSearchBase):
    """Dijkstra's shortest-path algorithm with multi-criteria edge & transfer costs."""

    @property
    def name(self) -> str:
        return "dijkstra"


class AStarRoutingStrategy(_LineAwareSearchBase):
    """A* Search using an admissible geographic lower-bound heuristic."""

    # Conservative max metro speed (~80 km/h = 1.333 km/min) to preserve admissibility
    MAX_SPEED_KM_PER_MIN = 1.35

    @property
    def name(self) -> str:
        return "astar"

    def _heuristic(
        self,
        metro_graph: MetroGraph,
        station_id: int,
        destination_id: int,
        weights: RouteCriteriaWeights,
    ) -> float:
        u = metro_graph.network.get_station(station_id)
        v = metro_graph.network.get_station(destination_id)
        dist_km = _haversine_km(u.latitude, u.longitude, v.latitude, v.longitude)
        min_time_min = dist_km / self.MAX_SPEED_KM_PER_MIN
        return weights.w1_travel_time * min_time_min + weights.w4_distance * dist_km


class RoutePlanner:
    """Facade for computing primary and alternative metro routes."""

    def __init__(
        self,
        metro_graph: MetroGraph,
        strategy: RoutingStrategy | None = None,
    ) -> None:
        self.metro_graph = metro_graph
        self.strategy = strategy or AStarRoutingStrategy()

    def plan_route(
        self,
        source_id: int,
        destination_id: int,
        weights: RouteCriteriaWeights | None = None,
    ) -> RouteResult:
        """Compute the primary route using the configured strategy."""
        return self.strategy.find_route(self.metro_graph, source_id, destination_id, weights)

    def plan_with_alternatives(
        self,
        source_id: int,
        destination_id: int,
        weights: RouteCriteriaWeights | None = None,
    ) -> dict[str, RouteResult | list[RouteResult]]:
        """Return primary route plus distinct alternative routes (e.g. min-interchange)."""
        primary = self.plan_route(source_id, destination_id, weights)
        alternatives: list[RouteResult] = []

        # Alternative 1: Minimize interchanges heavily
        if len(primary.steps) > 1:
            min_transfer_weights = RouteCriteriaWeights(
                w1_travel_time=1.0,
                w2_waiting_time=1.0,
                w3_interchange_penalty=25.0,
                w4_distance=0.1,
            )
            alt_transfer = self.strategy.find_route(
                self.metro_graph, source_id, destination_id, min_transfer_weights
            )
            if alt_transfer.station_ids != primary.station_ids:
                alternatives.append(alt_transfer)

            # Alternative 2: Block middle edge of primary route to find a physically distinct path
            mid_step = primary.steps[len(primary.steps) // 2]
            alt_graph = MetroGraph(
                self.metro_graph.network,
                blocked_edges={(mid_step.from_station_id, mid_step.to_station_id)},
            )
            try:
                alt_detour = self.strategy.find_route(alt_graph, source_id, destination_id, weights)
                if alt_detour.station_ids not in (
                    [primary.station_ids] + [a.station_ids for a in alternatives]
                ):
                    alternatives.append(alt_detour)
            except InvalidRouteError:
                pass

        return {"recommended": primary, "alternatives": alternatives}
