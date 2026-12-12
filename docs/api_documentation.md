# METROFLOW API Documentation

Interactive OpenAPI/Swagger documentation is available at `http://127.0.0.1:8000/docs`.

## Endpoints
- `GET /` — Service metadata
- `GET /api/health` — Health check
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` — JWT authentication
- `GET /api/stations`, `GET /api/stations/{station_id}` — Station list & details
- `GET /api/lines`, `GET /api/lines/{line_id}` — Metro lines & ordered stations
- `GET /api/network` — Full graph nodes, lines, and directed edges
- `GET /api/routes?source=ID&destination=ID&algorithm=astar|dijkstra` — Recommended & alternative routes
- `GET /api/demand`, `GET /api/demand/station/{station_id}` — Historical demand analytics
- `GET /api/predictions`, `GET /api/predictions/station/{station_id}` — ML demand forecasts & metrics
- `GET /api/congestion` — Estimated station & segment load ratios
- `POST /api/optimization/run`, `GET /api/optimization`, `GET /api/optimization/{run_id}` — Frequency & schedule optimization
- `GET /api/analytics/summary`, `GET /api/analytics/comparison`, `GET /api/reports/provenance` — Admin KPIs, comparisons & provenance
- `POST /api/simulator/start`, `POST /api/simulator/pause`, `POST /api/simulator/resume`, `POST /api/simulator/reset`, `GET /api/simulator/status`, `GET /api/simulator/trains`, `GET /api/simulator/trains/{train_id}`, `POST /api/simulator/delay`, `POST /api/simulator/disruption`, `GET /api/simulator/events`, `WS /api/simulator/ws` — Live Metro Operations Simulator (admin RBAC on controls)
- `POST /api/scenarios`, `GET /api/scenarios`, `GET /api/scenarios/{scenario_id}`, `POST /api/scenarios/{scenario_id}/run`, `GET /api/scenarios/{scenario_id}/results`, `POST /api/scenarios/compare`, `DELETE /api/scenarios/{scenario_id}` — What-if Scenario Lab (admin RBAC)
