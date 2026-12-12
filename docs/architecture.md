# METROFLOW System Architecture

## Layered Architecture

1. **Frontend Layer (`frontend/`):**
   - React 19 + Vite 6 + Tailwind CSS v4 + React Router v7 + Axios + React-Leaflet + Recharts.
   - **Passenger Platform:** Overview (`/`), Passenger Hub (`/passenger`), Route Planner (`/route-planner`), Station Directory (`/stations`).
   - **Admin Platform (protected via footer `/admin/login`):** Admin KPIs (`/admin`), Operations Simulator (`/simulator`), Scenario Lab (`/scenarios`), Demand Analytics (`/analytics`), ML Predictions (`/predictions`), Congestion (`/congestion`), Optimization Center (`/optimization`), Reports & Provenance (`/reports`).
   - No metro network data is hardcoded in React; all data is fetched from FastAPI REST endpoints.

2. **API Layer (`backend/app/api/`):**
   - FastAPI REST endpoints with Pydantic v2 validation, CORS middleware, JWT Bearer authentication (`python-jose` + `bcrypt`), and centralized domain exception handlers in `main.py`.

3. **Service Layer (`backend/app/services/`):**
   - Orchestrates database sessions, core engines, and ML predictors without placing business logic in route handlers.

4. **Business Logic & ML Layer (`backend/app/core/` & `backend/ml/`):**
   - `MetroNetwork` & `MetroGraph` (NetworkX `MultiDiGraph`)
   - `RoutePlanner` (Strategy Pattern: `DijkstraRoutingStrategy`, `AStarRoutingStrategy`)
   - `DemandAnalysisEngine` (Pandas & NumPy)
   - `DemandPredictor` & `ModelFactory` (chronological validation, MAE/RMSE/R²)
   - `CongestionAnalyzer` (load ratio & segment estimates with prototype disclaimers)
   - `FrequencyOptimizer` & `ScheduleOptimizer` (HiGHS MILP via `scipy.optimize.milp`)

5. **Data Layer (`backend/app/models/`, `backend/data/`, Alembic):**
   - 11 SQLAlchemy 2.0 ORM tables managed by Alembic migrations.
   - PostgreSQL-ready (`docker-compose.yml` + `psycopg`), with documented SQLite fallback (`backend/data/metroflow.db`) when a local PostgreSQL server is not running.
