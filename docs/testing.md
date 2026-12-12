# METROFLOW Testing Documentation

## Backend Suite (`pytest`)
Run from `backend/`:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
- `tests/test_health.py` (2 tests): Root & `/api/health`
- `tests/test_data_pipeline.py` (7 tests): Exceptions, batch generator, GTFS helpers, `StationNormalizer`, ridership cleaning, `validate_data.py`
- `tests/test_network.py` (3 tests): DB network loading, invalid station error, edge blocking
- `tests/test_routing.py` (5 tests): Dijkstra & A* parity, interchange counting, zero-cost same-station, blocked routes, alternatives
- `tests/test_demand.py` (2 tests): Full 95,616-row summary, no corridor double-counting, date/station/weekday-weekend filters
- `tests/test_prediction.py` (3 tests): `ModelFactory`, chronological split (no leakage), saved model forecast inference
- `tests/test_congestion.py` (2 tests): Threshold classification, DB congestion analysis
- `tests/test_optimization.py` (2 tests): `FrequencyOptimizer` MILP + DB persistence, `ScheduleOptimizer` headway & fleet constraints
- `tests/test_api.py` (4 tests): End-to-end REST API integration across all routes + JWT auth
- `tests/test_simulator.py` (2 tests): `TrainSimulationEngine` movement/delay/disruption, admin RBAC & simulator API lifecycle
- `tests/test_scenarios.py` (1 test): Scenario Lab CRUD, validation, demand multiplier, forecast/historical execution, comparison, delete, and admin RBAC

**Total Backend Tests:** `33 passed`

## Frontend Suite (`vitest` + `vite build`)
Run from `frontend/`:
```powershell
npm test
npm run build
```
- `src/App.test.jsx` (3 tests): Router + Home KPIs, `OperationsSimulator` controls & train panel, `ScenarioLab` form & history (`3 passed`)
- Production bundle (`vite build`): `577` modules transformed cleanly.
