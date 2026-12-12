# METROFLOW

**Intelligent Metro Network Analysis and Public Transport Optimization System**

Target Network: **Bengaluru Namma Metro (BMRCL)**

> **Disclaimer:** METROFLOW is a decision-support prototype for academic and engineering demonstration, not an official BMRCL operational control system. Historical RTI ridership, unofficial community GTFS schedules, simulated train movements, and optimization/congestion estimates are strictly separated and labeled.

---

## Key Capabilities
1. **Real Namma Metro Data Pipeline:** Ingests `Vonter/bmrcl-gtfs` (4 lines, 88 stations, 174 directed segments) and `Vonter/bmrcl-ridership-hourly` (95,616 RTI hourly entry/exit records across 83 stations) with SHA-256 provenance tracking.
2. **Multi-Criteria Metro Routing:** NetworkX graph + Strategy Pattern (`A*` Search and `Dijkstra`) supporting configurable travel, waiting, interchange, and distance weights.
3. **Demand Analytics:** Hourly, daily, weekday/weekend, station ranking, and double-count-free corridor attribution.
4. **ML Demand Forecasting:** Chronologically validated Moving Average, Linear Regression, Random Forest, and Gradient Boosting (`R² = 0.9460`).
5. **Congestion Detection:** Prototype load-ratio estimation (`Low`, `Moderate`, `High`, `Critical`) at station and segment levels.
6. **Frequency & Schedule Optimization:** Exact MILP (`scipy.optimize.milp` / HiGHS) optimizing hourly trains/hour, headways, and discrete 5-minute departure slots subject to fleet and headway constraints.
7. **Live Metro Operations Simulator (Add-on):** Simulates trains moving across all 88 stations with coordinate interpolation, station dwell times, delay propagation, disruption injection, and estimated passenger loads.
8. **What-if Scenario Lab (Add-on):** Interactive admin lab to test demand multipliers, forecast vs. historical demand, fleet limits, and headway bounds, reusing the MILP engines for side-by-side comparison.
9. **Full-Stack Dashboard:** FastAPI REST/WebSocket API + React/Vite/Tailwind/Leaflet/Recharts web application with footer-accessible Admin Login (`JWT`).

## Running Locally

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- Swagger UI: `http://127.0.0.1:8000/docs`
- PostgreSQL option: `docker compose up -d postgres` and set `DATABASE_URL` in `.env` (defaults to SQLite fallback `backend/data/metroflow.db`).

### 2. Frontend
```powershell
cd frontend
npm run dev
```
- Web UI: `http://localhost:5173` (Passenger interface at `/`; Admin Login via footer link `/admin/login`).

### 3. Automated Tests
- Backend: `cd backend; .\.venv\Scripts\python.exe -m pytest -v` (`33 passed`)
- Frontend: `cd frontend; npm test` (`3 passed`) and `npm run build`
