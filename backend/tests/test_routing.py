"""Tests for Dijkstra and A* routing strategies on the Bengaluru Metro graph."""

import pytest

from app.core.graph import MetroGraph
from app.core.network import MetroNetwork
from app.core.routing import (
    AStarRoutingStrategy,
    DijkstraRoutingStrategy,
    RouteCriteriaWeights,
    RoutePlanner,
)
from app.database import SessionLocal
from app.utils.exceptions import InvalidRouteError, InvalidStationError


def _load_graph() -> MetroGraph:
    with SessionLocal() as db:
        network = MetroNetwork.from_db(db)
    return MetroGraph(network)


def test_same_line_route_dijkstra_and_astar_match() -> None:
    graph = _load_graph()
    src = graph.network.stations_by_code["WHTM"].id
    dst = graph.network.stations_by_code["IDN"].id

    dijkstra_res = DijkstraRoutingStrategy().find_route(graph, src, dst)
    astar_res = AStarRoutingStrategy().find_route(graph, src, dst)

    assert dijkstra_res.interchange_count == 0
    assert astar_res.interchange_count == 0
    assert dijkstra_res.total_cost == pytest.approx(astar_res.total_cost)
    assert dijkstra_res.total_travel_time_minutes > 0
    assert dijkstra_res.total_distance_km > 10.0


def test_interchange_route_counts_transfer() -> None:
    graph = _load_graph()
    # Indiranagar (Purple) to Jayanagar (Green) requires interchange at Majestic
    src = graph.network.stations_by_code["IDN"].id
    dst = graph.network.stations_by_code["JYN"].id

    dijkstra_res = DijkstraRoutingStrategy().find_route(graph, src, dst)
    astar_res = AStarRoutingStrategy().find_route(graph, src, dst)

    assert dijkstra_res.interchange_count == 1
    assert astar_res.interchange_count == 1
    assert dijkstra_res.total_cost == pytest.approx(astar_res.total_cost)
    assert any(step.is_transfer for step in astar_res.steps)


def test_same_source_and_destination_returns_zero_cost() -> None:
    graph = _load_graph()
    kgwa = graph.network.stations_by_code["KGWA"].id
    res = AStarRoutingStrategy().find_route(graph, kgwa, kgwa)
    assert res.total_cost == 0.0
    assert res.steps == []


def test_route_planner_invalid_station_and_blocked_route() -> None:
    graph = _load_graph()
    planner = RoutePlanner(graph)
    kgwa = graph.network.stations_by_code["KGWA"].id

    with pytest.raises(InvalidStationError):
        planner.plan_route(kgwa, 999999)

    # Block all outgoing edges from Whitefield terminal
    whtm = graph.network.stations_by_code["WHTM"].id
    blocked = {(whtm, e.to_station_id) for e in graph.neighbors(whtm)}
    isolated_graph = MetroGraph(graph.network, blocked_edges=blocked)
    with pytest.raises(InvalidRouteError):
        RoutePlanner(isolated_graph).plan_route(whtm, kgwa)


def test_route_planner_with_alternatives() -> None:
    graph = _load_graph()
    src = graph.network.stations_by_code["IDN"].id
    dst = graph.network.stations_by_code["JYN"].id
    res = RoutePlanner(graph).plan_with_alternatives(
        src, dst, RouteCriteriaWeights(w1_travel_time=1.0, w3_interchange_penalty=6.0)
    )
    assert res["recommended"].station_ids[0] == src
    assert res["recommended"].station_ids[-1] == dst
