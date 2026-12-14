# METROFLOW — 3-Member Project Presentation & Explanation Report

**Project:** METROFLOW – Intelligent Metro Network Analysis and Public Transport Optimization System  
**Target Network:** Bengaluru Namma Metro (BMRCL)  
**Team Split:** 3 Presenters (1 Admin Panel Lead + 2 Architecture/Data/Engine/Passenger Leads)

---

## Presenter 1: Administration Platform & Decision-Support Control Center
**Focus:** Everything behind `/admin/login` — live operations simulation, what-if scenario testing, demand analytics, ML forecasting, congestion monitoring, optimization, and audit reports.

### 1.1 Access Control & Navigation
- **Footer-Only Entry:** `Admin Login` (`/admin/login`, `AdminLogin.jsx`) is placed in the footer so passenger navigation stays uncluttered.
- **JWT + RBAC Guard:** Uses `POST /api/auth/login` and `POST /api/auth/register` (`role="admin"`). `AdminGuard.jsx` protects all 8 admin routes and renders the in-page operations bar.

### 1.2 Admin Pages to Demonstrate
1. **Admin KPIs (`AdminDashboard.jsx` — `/admin`):**
   - Displays network KPIs (`88` stations, `4` lines, `95,616` historical records, peak hour `18:00`), busiest stations, latest optimization runs, and the full metro map.
2. **Live Metro Operations Simulator (`OperationsSimulator.jsx` — `/simulator`):**
   - Visualizes simulated trains moving across real Namma Metro coordinates on Leaflet (`MetroMap.jsx`).
   - Controls: **Start**, **Pause**, **Resume**, **Reset**, **Speed (`1x`–`10x`)**, **Delay Train (`+5m`/`+10m`/`+15m`)**, and **Disrupt Station**.
   - Shows selected train details (current/next station, ETA, delay, simulated passenger load) and the live event log with clear simulation disclaimers.
3. **What-if Scenario Lab (`ScenarioLab.jsx` — `/scenarios`):**
   - Lets admins test demand multipliers (`0.5x`–`2.0x`), demand source (`Historical RTI` vs `ML Forecast`), time periods, fleet limits, capacity, and headway bounds.
   - Reuses the backend MILP optimizers, saves scenario history, plots Recharts comparisons, and compares multiple scenarios side by side (explicitly marking operating cost unavailable without verified unit-cost inputs).
4. **Demand Analytics (`DemandAnalytics.jsx` — `/analytics`):**
   - Interactive filters (`Line`, `Station`, `Weekday/Weekend`) with Recharts hourly profile, daily trend, corridor attribution, and weekday vs. weekend cards.
5. **ML Predictions (`Predictions.jsx` — `/predictions`):**
   - Station-wise `12h`/`24h`/`48h` hourly demand forecasts plotted against recent actuals, plus chronological evaluation metrics (`MAE`, `RMSE`, `R²`) for all 4 models.
6. **Congestion Detection (`Congestion.jsx` — `/congestion`):**
   - Configurable hour and train capacity (`900`/`1200`/`1500`) classifying stations into `Low`, `Moderate`, `High`, and `Critical` with prototype assumption disclaimers.
7. **Optimization Center (`Optimization.jsx` — `/optimization`):**
   - Runs `FrequencyOptimizer` and `ScheduleOptimizer` for any line and compares baseline vs. optimized waiting time, train trips, and departure headways.
8. **Reports (`Reports.jsx` — `/reports`):**
   - Displays dataset SHA-256 provenance records and exports saved optimization runs as CSV.

---

## Presenter 2: Real-World Data Pipeline, Database Design & Passenger Platform
**Focus:** How real Namma Metro data is collected, cleaned, stored in the database, modeled as a graph, and served to passengers.

### 2.1 Real-World Data Collection & Provenance (`backend/scripts/`, `backend/app/utils/`)
- **Sources:**
  - **Namma Metro GTFS (`Vonter/bmrcl-gtfs`):** `4` lines (`PURPLE`, `GREEN`, `YELLOW`, `PINK`), `88` parent stations (`3` interchanges), `91` line-station sequences, `174` directed track connections, and schedule summaries.
  - **BMRCL Hourly Ridership (`Vonter/bmrcl-ridership-hourly`, RTI-sourced):** `95,616` merged hourly entry/exit rows across `83` stations (`2025-08-01` to `2025-09-30`), explicitly labeling `92,280` `verified_rti` and `3,336` `partial_rti_exits_only`.
- **Pipeline Scripts:**
  - `import_gtfs.py` (Haversine distances + median timetable travel times), `import_stations.py` (`StationNormalizer` resolving legacy aliases & `;`-delimited RTI codes), `import_ridership.py` (batched generator `iter_dataframe_batches`), `validate_data.py` (schema, Bengaluru bounds, `0` unmatched codes), and `load_database.py`.
  - Records SHA-256 checksums and licenses in `data_sources` and `provenance_*.json`.

### 2.2 Database Architecture (`backend/app/models/`, `backend/alembic/`)
- **16 SQLAlchemy 2.0 Tables** managed by Alembic migrations (`20d8382feb23` & `11b5d66bad11`):
  - Core: `metro_lines`, `stations`, `line_stations`, `station_connections`, `ridership`, `train_schedules`, `demand_predictions`, `optimization_runs`, `optimization_results`, `data_sources`, `users`.
  - Add-ons: `simulation_sessions`, `simulated_trains`, `simulation_events`, `scenarios`, `scenario_results`.
- **PostgreSQL + SQLite Fallback:** Configured for PostgreSQL 16 (`docker-compose.yml`, `psycopg`) with SQLite WAL-mode fallback (`backend/data/metroflow.db`).

### 2.3 Passenger Platform (`frontend/src/pages/`)
- **Overview (`Home.jsx`):** Full-screen landing view with live KPIs, corridor list, and busiest stations.
- **Passenger Hub (`PassengerDashboard.jsx`):** Interactive Leaflet map (`MetroMap.jsx`) + searchable 88-station list; clicking any station flies the map to it, shows served lines, and links to Route Planner.
- **Route Planner (`RoutePlanner.jsx`):** Selects origin/destination and `A*` vs. `Dijkstra`, displaying travel time, interchanges, distance, step-by-step stations, alternative routes, and highlighted path on the map.
- **Stations Directory (`Stations.jsx`):** Filterable table of all 88 stations, coordinates, interchange badges, and RTI data availability.

---

## Presenter 3: Core Algorithms, ML, Optimization, Backend API & Testing
**Focus:** The mathematical/AI engines, FastAPI layered architecture, security, and automated verification.

### 3.1 Graph & Multi-Criteria Routing (`backend/app/core/network.py`, `graph.py`, `routing.py`)
- `MetroNetwork` loads stations and edges from DB; `MetroGraph` builds a NetworkX `MultiDiGraph` with edge-blocking support.
- **Strategy Pattern (`RoutingStrategy` ABC):** `DijkstraRoutingStrategy` and `AStarRoutingStrategy` search over `(station_id, active_line_id)` using configurable weights `C = w1*T + w2*W + w3*X + w4*D`.

### 3.2 Demand Analytics, ML Forecasting & Congestion (`demand_engine.py`, `backend/ml/`, `congestion.py`)
- **Demand Engine:** Pandas/NumPy aggregations with double-count prevention (interchange stations split across served lines in corridor attribution).
- **ML Pipeline:** Strict `.shift(1)` lag/rolling features (no future leakage) + chronological 80/20 split (`74,866` train / `18,758` test). `ModelFactory` evaluates 4 models; **Gradient Boosting** is selected (`MAE: 59.74`, `RMSE: 113.13`, `R²: 0.9460`).
- **Congestion Analyzer:** Estimates station & segment load ratios (`Load / Capacity`) using configurable thresholds (`<0.50` Low, `0.50–0.75` Moderate, `0.75–0.90` High, `>=0.90` Critical).

### 3.3 Optimization & Simulation Engines (`frequency_optimizer.py`, `schedule_optimizer.py`, `simulator.py`)
- **Frequency Optimizer:** Combines formula baseline `N = ceil(P / (C * L))` with exact **HiGHS MILP** (`scipy.optimize.milp`) minimizing wait cost + overcrowding penalty + operating cost subject to fleet and headway bounds.
- **Schedule Optimizer:** Allocates discrete 5-minute departure slots enforcing min/max headway and round-trip fleet limits.
- **Simulation Engine:** `TrainSimulationEngine` interpolates coordinates, manages dwell times, propagates delays, and logs events.

### 3.4 FastAPI Backend, Security & Testing
- **Layered API:** Route handlers → Service layer (`services/`) → Core/ML engines → ORM/Repositories, with Pydantic validation, centralized `MetroflowError` exception handlers, and Swagger UI (`/docs`).
- **Security:** `bcrypt` password hashing, JWT Bearer auth, and `require_admin` RBAC.
- **Automated Verification:** **33/33 backend Pytest tests** passing + **3/3 frontend Vitest tests** passing + clean **Vite production build** (`577` modules).
