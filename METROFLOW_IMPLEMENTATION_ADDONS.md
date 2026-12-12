# METROFLOW — Implementation Add-ons
## Feature 1: Live Metro Operations Simulator
## Feature 2: What-if Scenario Lab

**Project:** METROFLOW – Intelligent Metro Network Analysis and Optimization Platform  
**Reference Network:** Bengaluru Namma Metro  
**Implementation Environment:** Existing FastAPI + React + Vite + PostgreSQL application

---

# 1. Objective

Extend the existing METROFLOW application by implementing two advanced features:

1. Live Metro Operations Simulator
2. What-if Scenario Lab

Both features must integrate with the existing backend, database, optimization engines, metro network and React frontend.

**Important:** Do not rebuild existing functionality. Extend the current implementation while preserving all existing working features and tests.

# 2. Existing Project Context

The application already contains:

### Backend
- FastAPI
- SQLAlchemy 2.0
- PostgreSQL 16
- NetworkX MetroGraph
- MetroNetwork
- Dijkstra and A* routing
- DemandAnalysisEngine
- DemandPredictor
- CongestionAnalyzer
- FrequencyOptimizer
- ScheduleOptimizer
- JWT authentication and admin authorization

### Existing Data
- 4 metro lines
- 88 parent stations
- 91 line-station sequences
- 174 directed connections
- Historical ridership records
- GTFS schedules and timetable information

### Frontend
- React + Vite
- Axios API client
- Leaflet metro network map
- Passenger dashboard
- Admin dashboard
- Demand analytics
- Predictions
- Congestion monitor
- Optimization center
- Reports

First inspect the actual repository and verify filenames, schemas, API contracts and implementation status.

---

# 3. FEATURE ONE: LIVE METRO OPERATIONS SIMULATOR

## 3.1 Purpose

Develop a simulation engine that visualizes metro trains moving across the existing 88-station network.

This is a simulated operational environment, not a live BMRCL tracking system.

The simulator should use the existing metro network, station coordinates, connections and timetable data wherever possible.

## 3.2 Core Functionalities

### A. Train Simulation

Implement a TrainSimulationEngine.

Each simulated train should contain:

- train_id
- line_id
- current_station_id
- next_station_id
- direction
- status
- departure_time
- estimated_arrival_time
- delay_minutes
- estimated_passenger_load
- capacity
- simulation_timestamp

Possible statuses:

- Scheduled
- Running
- At Station
- Delayed
- Disrupted
- Completed

### B. Train Movement

Implement realistic movement between connected stations.

Requirements:

1. Load station and connection information from the database.
2. Load the relevant line sequence and timetable information.
3. Initialize trains at valid starting stations.
4. Calculate travel progress between stations.
5. Update train positions at configurable simulation intervals.
6. Handle station dwell time.
7. Support trains travelling in both directions.
8. Prevent invalid movement between disconnected stations.
9. Support pause, resume and reset operations.

Train positions must use actual station coordinates.

For a train travelling between two stations, interpolate its map position using the coordinates of the connected stations.

### C. Delay Simulation

Allow administrators to introduce simulated delays.

Examples:

- Add a 5-minute delay.
- Add a 10-minute delay.
- Delay a selected train.
- Simulate a station stoppage.
- Simulate a blocked track segment.

When a disruption occurs:

- Update the affected train's status.
- Identify affected downstream trains where the simulation model supports it.
- Display the disruption on the map.
- Provide a clear explanation that the event is simulated.

### D. Passenger Load Simulation

Use historical ridership and available demand predictions to estimate passenger loads.

Requirements:

- Estimate passenger load by station and time period.
- Estimate segment-level load where the available data supports it.
- Display the load ratio.
- Identify low, moderate, high and critical estimated load conditions.
- Display uncertainty and assumptions.

Do not treat station entries as direct measurements of train occupancy.

If actual train occupancy is unavailable, clearly label all occupancy values as estimates or simulation outputs.

## 3.3 Frontend Design

Create a new admin page:

`OperationsSimulator.jsx`

Suggested layout:

**Top KPI section**
- Active simulated trains
- Running trains
- Delayed trains
- Disrupted services

**Main section**
- Large interactive Leaflet metro map.
- Animated train markers.
- Existing 4 metro line colors.
- Station and interchange markers.
- Train selection and status information.

**Side panel**
- Selected train information.
- Current station.
- Next station.
- Estimated arrival.
- Delay information.
- Estimated passenger load.

**Control panel**
- Start simulation
- Pause simulation
- Resume simulation
- Reset simulation
- Simulation speed selector
- Trigger delay
- Simulate station disruption

**Bottom section**
- Train movement timeline.
- Disruption event log.
- Service status summary.

Use a clean, premium, modern metro-control-room design.

The map should be the main visual element.

## 3.4 Backend APIs

Create appropriate endpoints following existing project conventions.

Suggested APIs:

- `POST /api/simulator/start`
- `POST /api/simulator/pause`
- `POST /api/simulator/resume`
- `POST /api/simulator/reset`
- `GET /api/simulator/status`
- `GET /api/simulator/trains`
- `GET /api/simulator/trains/{train_id}`
- `POST /api/simulator/delay`
- `POST /api/simulator/disruption`
- `GET /api/simulator/events`

Use WebSockets or an appropriate polling mechanism for updating train positions.

Prefer WebSockets if the existing architecture supports them cleanly.

Implement proper admin authorization for simulator controls.

Passenger users must not be able to change simulation settings.

## 3.5 Database Changes

Inspect the existing database before adding tables.

Add only the tables required.

Suggested tables:

### simulation_sessions
- id
- session_name
- status
- simulation_speed
- started_at
- ended_at
- created_by

### simulated_trains
- id
- session_id
- train_code
- line_id
- current_station_id
- next_station_id
- direction
- status
- delay_minutes
- estimated_load
- capacity
- updated_at

### simulation_events
- id
- session_id
- train_id
- event_type
- station_id
- description
- event_timestamp
- metadata

Use SQLAlchemy models and Alembic migrations.

Ensure simulation data does not overwrite actual GTFS or historical ridership records.

---

# 4. FEATURE TWO: WHAT-IF SCENARIO LAB

## 4.1 Purpose

Build an interactive decision-support environment that allows administrators to test different metro operating conditions.

The administrator should be able to modify operating assumptions and compare the results produced by the existing optimization engines.

This feature must reuse:

- FrequencyOptimizer
- ScheduleOptimizer
- DemandPredictor
- DemandAnalysisEngine
- CongestionAnalyzer

Do not create duplicate optimization algorithms.

## 4.2 Scenario Configuration

Create a scenario configuration interface.

Allow administrators to configure:

### Demand
- Select metro line.
- Select date.
- Select time period.
- Select historical or forecast demand.
- Adjust demand using a percentage multiplier.

### Fleet
- Available train count.
- Train capacity.
- Minimum headway.
- Maximum headway.
- Target load factor.

### Operating Conditions
- Operating hours.
- Minimum departure interval.
- Maximum departure interval.
- Round-trip duration, where supported.
- Service constraints.

Validate all inputs.

Use configurable defaults and document prototype assumptions.

## 4.3 Scenario Execution

When the administrator clicks Run Scenario:

1. Validate configuration.
2. Retrieve the selected historical or predicted demand.
3. Apply the configured demand multiplier.
4. Retrieve the selected line's existing operating parameters.
5. Run the existing frequency optimization engine.
6. Run schedule optimization where applicable.
7. Validate fleet and headway constraints.
8. Calculate comparison metrics.
9. Save the scenario configuration and results.
10. Return the result to the frontend.

Use background execution if optimization takes significant time.

Do not block FastAPI's asynchronous event loop with long-running CPU-bound tasks.

## 4.4 Scenario Comparison

Allow administrators to compare:

- Existing baseline.
- Scenario A.
- Scenario B.
- Optimized recommendation.

Display the following metrics:

| Metric | Description |
|---|---|
| Trains per hour | Recommended service frequency |
| Headway | Time between train departures |
| Estimated waiting time | Modelled passenger waiting time |
| Estimated load ratio | Modelled passenger load against capacity |
| Fleet requirement | Number of trains required |
| Operating cost | Only when a defensible cost model exists |
| Constraint status | Whether the proposed schedule is feasible |

Do not invent operating cost figures.

If financial inputs are unavailable, display the cost metric as unavailable rather than presenting an arbitrary estimate.

## 4.5 Frontend Design

Create a new admin page:

`ScenarioLab.jsx`

Suggested layout:

### Header
What-if Scenario Lab

Subtitle:
Explore alternative metro operating conditions and evaluate optimization outcomes.

### Configuration panel

- Metro line selector.
- Date selector.
- Time-period selector.
- Demand source selector.
- Demand multiplier slider.
- Fleet availability input.
- Train capacity input.
- Target load factor slider.
- Minimum headway input.
- Maximum headway input.

### Actions

- Run Scenario
- Save Scenario
- Reset Configuration

### Results dashboard

Display:

- Recommended trains per hour.
- Recommended headway.
- Estimated waiting time.
- Estimated load ratio.
- Fleet requirement.
- Optimization feasibility.

### Comparison charts

Include:

1. Baseline vs optimized frequency.
2. Baseline vs optimized headway.
3. Estimated passenger load comparison.
4. Waiting-time comparison.
5. Scenario comparison table.

### Scenario history

Show previously executed scenarios.

Allow administrators to reopen and compare saved results.

Use Recharts for charts and the existing Axios API client for backend communication.

---

# 5. Backend API Design

Suggested endpoints:

### Scenario APIs

- `POST /api/scenarios`
- `GET /api/scenarios`
- `GET /api/scenarios/{scenario_id}`
- `POST /api/scenarios/{scenario_id}/run`
- `GET /api/scenarios/{scenario_id}/results`
- `POST /api/scenarios/compare`
- `DELETE /api/scenarios/{scenario_id}`

Use existing authentication and require admin permissions for creating, running and deleting scenarios.

Validate all request and response schemas using Pydantic.

Store the complete scenario configuration and results.

## 5.1 Database Changes

Inspect existing optimization tables first.

Extend existing tables if appropriate instead of creating duplicates.

Suggested additional tables:

### scenarios
- id
- scenario_name
- line_id
- date
- time_period
- demand_source
- demand_multiplier
- available_fleet
- train_capacity
- target_load_factor
- min_headway
- max_headway
- status
- created_by
- created_at

### scenario_results
- id
- scenario_id
- baseline_frequency
- optimized_frequency
- baseline_headway
- optimized_headway
- estimated_waiting_time
- estimated_load_ratio
- fleet_requirement
- feasibility_status
- result_metadata
- created_at

Use Alembic migrations.

Preserve existing optimization history.

---

# 6. Integration Requirements

Both features must work with the existing METROFLOW application.

### Simulator integration

- Use existing 88 station coordinates.
- Use existing metro line relationships.
- Use existing connection graph.
- Use timetable information where available.
- Use demand and congestion engines for estimated passenger loads.
- Display simulation status independently from real-world service status.

### Scenario Lab integration

- Use existing demand prediction outputs.
- Reuse existing frequency optimization.
- Reuse existing schedule optimization.
- Store scenario history.
- Provide comparison results.
- Maintain reproducibility using saved input configurations.

### Frontend integration

Add both features to the admin navigation:

- Operations Simulator
- Scenario Lab

Do not expose admin controls to passenger users.

Preserve existing passenger navigation and pages.

---

# 7. Testing Requirements

## Simulator tests

- Test simulation initialization.
- Test train movement.
- Test forward and reverse directions.
- Test station arrival.
- Test pause and resume.
- Test reset.
- Test delay handling.
- Test station disruption.
- Test invalid station connections.
- Test admin authorization.
- Test WebSocket or polling updates.

## Scenario Lab tests

- Test scenario configuration validation.
- Test demand multiplier calculations.
- Test frequency optimizer integration.
- Test schedule optimizer integration.
- Test fleet constraints.
- Test minimum and maximum headway constraints.
- Test infeasible scenarios.
- Test scenario persistence.
- Test comparison results.
- Test admin authorization.

## Frontend tests

- Simulator page rendering.
- Simulation controls.
- Train information panel.
- Scenario configuration form.
- Scenario execution.
- Results visualization.
- Scenario comparison.

Run the existing test suite after implementation.

Do not break the existing 30 backend tests or frontend tests.

---

# 8. Implementation Phases

Implement in the following order.

### Phase 1 — Repository Inspection

- Inspect the current backend and frontend.
- Read DEVELOPMENT_PROGRESS.md.
- Review existing models and API routes.
- Identify reusable services.
- Identify database migration requirements.
- Prepare a feature implementation plan.

Do not modify files until the inspection is complete.

### Phase 2 — Simulator Backend

- Implement TrainSimulationEngine.
- Implement simulation session management.
- Implement train movement.
- Implement delay and disruption handling.
- Add database models and migrations.
- Implement simulator APIs.
- Add automated tests.

### Phase 3 — Simulator Frontend

- Create OperationsSimulator.jsx.
- Implement animated train markers.
- Add simulation controls.
- Add train information panels.
- Add event timeline.
- Integrate with backend APIs.

### Phase 4 — Scenario Lab Backend

- Implement scenario schemas.
- Implement scenario service.
- Integrate existing optimization engines.
- Add scenario persistence.
- Implement comparison calculations.
- Add APIs and tests.

### Phase 5 — Scenario Lab Frontend

- Create ScenarioLab.jsx.
- Implement configuration form.
- Add optimization execution.
- Display results and charts.
- Add scenario history.
- Implement comparison interface.

### Phase 6 — Integration and Verification

- Integrate both features into admin navigation.
- Test all API workflows.
- Test database migrations.
- Run backend tests.
- Run frontend tests.
- Run production frontend build.
- Fix all regressions.

### Phase 7 — Documentation

Update:

- README.md
- DEVELOPMENT_PROGRESS.md
- docs/architecture.md
- docs/api_documentation.md
- docs/database.md
- docs/testing.md

Document simulation assumptions and distinguish actual historical data, forecasts, estimates and simulated events.

---

# 9. Antigravity Development Instructions

Act as a senior Python backend engineer, React developer and transportation optimization engineer.

Follow these rules:

1. Inspect the repository before coding.
2. Do not recreate existing working modules.
3. Reuse existing classes, APIs and database models wherever possible.
4. Do not hardcode metro station data in the frontend.
5. Do not fabricate real-time BMRCL operational information.
6. Clearly label simulated train positions and passenger loads.
7. Use modular architecture and type hints.
8. Use Pydantic validation.
9. Use proper exception handling.
10. Use database migrations for schema changes.
11. Maintain backward compatibility.
12. Run automated tests after each implementation phase.
13. Do not leave incomplete placeholders.
14. Update DEVELOPMENT_PROGRESS.md after each phase.
15. Keep the application runnable throughout development.

Implement one phase at a time.

After completing each phase:

- List files created.
- List files modified.
- Explain implementation decisions.
- Report test results.
- Report known limitations.
- Wait for confirmation before moving to the next phase.

# 10. Final Acceptance Criteria

The implementation is complete only when:

### Operations Simulator
- Simulated trains move across the real metro network structure.
- Train positions are visible on the interactive map.
- Simulation controls work.
- Delay and disruption simulations work.
- Estimated passenger loads are displayed with clear disclaimers.
- Simulation events are stored and retrievable.

### Scenario Lab
- Administrators can configure scenarios.
- Existing optimization engines are reused.
- Optimization results are persisted.
- Baseline and optimized outcomes can be compared.
- Feasibility constraints are respected.
- Scenario history works.

### Overall Application
- Existing passenger pages remain functional.
- Existing admin pages remain functional.
- Authentication and authorization work.
- Database migrations succeed.
- Existing and new tests pass.
- Frontend production build succeeds.
- Documentation is updated.

**Final goal:** METROFLOW should demonstrate an end-to-end intelligent metro management workflow: simulate network operations, configure alternative service conditions, optimize train frequency and evaluate the resulting operational improvements.

**Start with Phase 1 only. Do not implement both features in a single uncontrolled code-generation step.**