"""Tests for MetroNetwork and MetroGraph database loading."""

from app.core.graph import MetroGraph
from app.core.network import MetroNetwork
from app.database import SessionLocal
from app.utils.exceptions import InvalidStationError
import pytest


def test_network_loads_from_db() -> None:
    with SessionLocal() as db:
        network = MetroNetwork.from_db(db)

    assert len(network.lines) == 4
    assert len(network.stations) == 88
    assert len(network.edges) == 174
    interchanges = network.get_interchange_stations()
    assert len(interchanges) == 3
    assert "KGWA" in network.stations_by_code


def test_invalid_station_raises() -> None:
    with SessionLocal() as db:
        network = MetroNetwork.from_db(db)
    with pytest.raises(InvalidStationError):
        network.get_station(999999)


def test_metro_graph_blocks_edges() -> None:
    with SessionLocal() as db:
        network = MetroNetwork.from_db(db)
    full_graph = MetroGraph(network)
    kgwa = network.stations_by_code["KGWA"]
    full_neighbors = full_graph.neighbors(kgwa.id)
    assert len(full_neighbors) >= 3

    blocked_target = full_neighbors[0].to_station_id
    restricted_graph = MetroGraph(network, blocked_edges={(kgwa.id, blocked_target)})
    restricted_targets = {e.to_station_id for e in restricted_graph.neighbors(kgwa.id)}
    assert blocked_target not in restricted_targets
