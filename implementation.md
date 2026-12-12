# METROFLOW
## Complete Project Implementation Blueprint

**Project Title:** METROFLOW – Intelligent Metro Network Analysis and Public Transport Optimization System

**Project Type:** Advanced Python Programming Project

**Domain:** Smart Transportation / Urban Mobility / Data Science / Optimization

**Target Network:** Bengaluru Namma Metro (BMRCL)

**Development Approach:** Full-stack, modular, data-driven application

---

# 1. PROJECT OVERVIEW

## 1.1 Introduction

METROFLOW is an intelligent public transportation optimization platform designed to analyze, predict and optimize metro network operations using Python, machine learning, graph algorithms and mathematical optimization.

The system uses real-world Bengaluru Metro information, including station locations, metro corridors, historical passenger ridership and timetable-derived information.

It provides two interfaces:

1. Passenger Platform – Allows passengers to explore stations, find routes, estimate travel times and understand expected congestion.
2. Administration Platform – Allows administrators to analyze passenger demand, forecast ridership, identify congestion and generate optimized train frequency and scheduling recommendations.

The platform must be modular, scalable, maintainable and suitable for academic demonstration.

## 1.2 Primary Objectives

- Digitally represent the Bengaluru Metro network.
- Import and process real-world metro datasets.
- Analyze station-wise and hourly passenger demand.
- Predict future passenger demand.
- Identify high-demand stations and potentially congested segments.
- Calculate optimal passenger routes.
- Recommend train frequency based on passenger demand.
- Optimize train departure schedules subject to operational constraints.
- Compare baseline and optimized operating scenarios.
- Display results through an interactive dashboard.
- Demonstrate advanced Python programming concepts.

## 1.3 Important Data Integrity Rule

Use actual publicly available information wherever possible.

Never invent or present simulated passenger counts, train occupancy, live train locations or official operating schedules as actual BMRCL data.

Every dataset must have source information and a data-quality status.

When real data is unavailable:

- Clearly label estimated values.
- Clearly label simulated values.
- Store the assumptions used.
- Make the system capable of operating in demonstration mode.
- Separate actual historical records from generated scenarios.

The application is a decision-support prototype, not an official BMRC operational control system.

---

# 2. TECHNOLOGY STACK

## 2.1 Backend

- Python 3.11 or newer compatible release
- FastAPI
- Uvicorn
- Pydantic
- SQLAlchemy
- Alembic
- PostgreSQL
- psycopg
- Pandas
- NumPy

## 2.2 Machine Learning

- Scikit-learn
- Joblib
- Pandas
- NumPy
- Matplotlib
- Seaborn for offline analysis if needed

Initial models:

- Linear Regression
- Random Forest Regressor
- Gradient Boosting Regressor

Start with a simple baseline and compare more advanced models using chronological validation.

## 2.3 Optimization and Algorithms

- NetworkX
- Google OR-Tools
- Heapq
- Dijkstra's Algorithm
- A* Search
- Linear Programming
- Constraint Programming

## 2.4 Frontend

- React
- Vite
- JavaScript
- Tailwind CSS
- React Router
- Axios
- Leaflet
- React-Leaflet
- Recharts

## 2.5 Database

PostgreSQL.

Use SQLAlchemy ORM for database interactions and Alembic for schema migrations.

## 2.6 Testing

- Pytest
- HTTPX
- FastAPI TestClient
- React Testing Library
- Vitest

## 2.7 Development Tools

- Git and GitHub
- VS Code / Antigravity
- Postman
- PostgreSQL
- pgAdmin
- Docker (optional for deployment)

---

# 3. COMPLETE SYSTEM ARCHITECTURE

Build a layered architecture.

Frontend Layer:
- Passenger Interface
- Admin Dashboard
- Metro Network Map
- Analytics Dashboard
- Route Planner
- Optimization Center

API Layer:
- FastAPI
- REST API
- Request Validation
- Authentication and Authorization
- Error Handling

Business Logic Layer:
- Metro Network Engine
- Passenger Demand Engine
- Prediction Engine
- Congestion Detection Engine
- Route Optimization Engine
- Train Frequency Optimizer
- Schedule Optimization Engine
- Analytics Engine

Data Layer:
- PostgreSQL
- SQLAlchemy
- Raw CSV Datasets
- Processed Parquet Files
- Saved ML Models

Data Pipeline:
- Data Ingestion
- Data Validation
- Data Cleaning
- Data Transformation
- Feature Engineering
- Database Import
- Model Training

All layers must communicate through well-defined interfaces.

Do not put business logic inside API route files or React components.

---

# 4. REPOSITORY STRUCTURE

Create the following project structure:

```text
METROFLOW/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   │
│   │   ├── api/
│   │   │   ├── router.py
│   │   │   └── routes/
│   │   │       ├── auth.py
│   │   │       ├── stations.py
│   │   │       ├── lines.py
│   │   │       ├── routes.py
│   │   │       ├── demand.py
│   │   │       ├── predictions.py
│   │   │       ├── congestion.py
│   │   │       ├── optimization.py
│   │   │       └── analytics.py
│   │   │
│   │   ├── core/
│   │   │   ├── network.py
│   │   │   ├── graph.py
│   │   │   ├── routing.py
│   │   │   ├── demand_engine.py
│   │   │   ├── congestion.py
│   │   │   ├── frequency_optimizer.py
│   │   │   ├── schedule_optimizer.py
│   │   │   └── analytics.py
│   │   │
│   │   ├── models/
│   │   │   ├── station.py
│   │   │   ├── metro_line.py
│   │   │   ├── ridership.py
│   │   │   ├── schedule.py
│   │   │   ├── prediction.py
│   │   │   └── optimization.py
│   │   │
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   └── utils/
│   │
│   ├── ml/
│   │   ├── preprocessing.py
│   │   ├── feature_engineering.py
│   │   ├── train.py
│   │   ├── predict.py
│   │   ├── evaluate.py
│   │   └── saved_models/
│   │
│   ├── data/
│   │   ├── raw/
│   │   ├── processed/
│   │   ├── external/
│   │   └── README.md
│   │
│   ├── scripts/
│   │   ├── import_stations.py
│   │   ├── import_ridership.py
│   │   ├── import_gtfs.py
│   │   ├── validate_data.py
│   │   └── train_models.py
│   │
│   ├── tests/
│   │   ├── test_network.py
│   │   ├── test_routing.py
│   │   ├── test_demand.py
│   │   ├── test_prediction.py
│   │   ├── test_optimization.py
│   │   └── test_api.py
│   │
│   ├── requirements.txt
│   └── alembic/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── common/
│   │   │   ├── charts/
│   │   │   ├── maps/
│   │   │   └── dashboard/
│   │   │
│   │   ├── pages/
│   │   │   ├── Home.jsx
│   │   │   ├── PassengerDashboard.jsx
│   │   │   ├── RoutePlanner.jsx
│   │   │   ├── Stations.jsx
│   │   │   ├── AdminDashboard.jsx
│   │   │   ├── DemandAnalytics.jsx
│   │   │   ├── Predictions.jsx
│   │   │   ├── Congestion.jsx
│   │   │   ├── Optimization.jsx
│   │   │   └── Reports.jsx
│   │   │
│   │   ├── services/
│   │   │   └── api.js
│   │   │
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── context/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── main.jsx
│   │
│   ├── package.json
│   └── vite.config.js
│
├── docs/
│   ├── architecture.md
│   ├── database.md
│   ├── algorithms.md
│   ├── api_documentation.md
│   ├── dataset_sources.md
│   └── testing.md
│
├── .env.example
├── .gitignore
├── README.md
└── IMPLEMENTATION.md
```

Follow this structure. Small adjustments are permitted when technically justified, but maintain separation of responsibilities.

---

# 5. REAL-WORLD DATA COLLECTION

The system must prioritize real Bengaluru Metro information.

Investigate these sources:

## 5.1 BMRCL / OpenCity

Search for:
- BMRCL station-wise ridership.
- Historical station passenger entries and exits.
- Corridor information.
- Metro network information.

Reference:
https://opencity.in/

## 5.2 Hourly Ridership Dataset

Investigate the BMRCL hourly ridership dataset hosted on GitHub.

Find available:
- Station-hourly ridership files.
- Station-pair hourly ridership files.
- Passenger entry and exit information.
- CSV and Parquet files.

Do not assume every dataset is complete. Inspect the repository and available files first.

## 5.3 Namma Metro GTFS

Investigate the BMRCL GTFS community dataset.

Required GTFS files, where available:

- stops.txt
- routes.txt
- trips.txt
- stop_times.txt
- calendar.txt
- calendar_dates.txt

Extract:
- Station identifiers.
- Station names.
- Coordinates.
- Route information.
- Station sequences.
- Timetable-derived travel information.

Document that unofficial GTFS information and intermediate station timings may contain estimates.

## 5.4 Data Ingestion Requirements

Create reusable import scripts.

Each import script must:
1. Read the original file.
2. Validate required columns.
3. Handle missing values.
4. Normalize station identifiers.
5. Convert timestamps.
6. Detect duplicates.
7. Log invalid records.
8. Save cleaned data.
9. Import records into PostgreSQL.
10. Generate a summary of imported records.

Never silently discard data.

Create a data provenance record for each dataset.

If internet access or a source is unavailable, do not fabricate the dataset. Continue implementing the pipeline and provide instructions for manually adding the source files.

---

# 6. DATABASE DESIGN

Use PostgreSQL and SQLAlchemy.

Create these tables:

## 6.1 metro_lines

- id: Primary Key
- name
- color
- description

## 6.2 stations

- id: Primary Key
- station_code: Unique
- name
- latitude
- longitude
- is_interchange
- created_at

## 6.3 line_stations

- id: Primary Key
- line_id: Foreign Key
- station_id: Foreign Key
- sequence_number

Add unique constraints to prevent duplicate line-station relationships.

## 6.4 station_connections

- id: Primary Key
- from_station_id
- to_station_id
- line_id
- distance_km
- travel_time_minutes
- is_interchange

Support directional travel times if the source data requires it.

## 6.5 ridership

- id: Primary Key
- station_id
- timestamp
- entries
- exits
- source_id
- data_quality

## 6.6 train_schedules

- id: Primary Key
- line_id
- service_date
- start_time
- end_time
- headway_minutes
- source_id

Distinguish published timetable data from proposed optimization schedules.

## 6.7 demand_predictions

- id: Primary Key
- station_id
- forecast_timestamp
- predicted_demand
- model_version
- created_at

## 6.8 optimization_runs

- id: Primary Key
- scenario_name
- status
- objective_value
- configuration
- created_at

## 6.9 optimization_results

- id: Primary Key
- run_id
- line_id
- time_slot
- recommended_trains_per_hour
- recommended_headway
- estimated_waiting_time
- estimated_load_ratio

## 6.10 data_sources

- id: Primary Key
- source_name
- source_url
- license
- retrieved_at
- file_name
- checksum
- description

## 6.11 users

- id
- username
- email
- hashed_password
- role
- created_at

Implement foreign keys, indexes, unique constraints and database migrations.

Do not store plaintext passwords.

---

# 7. METRO NETWORK ENGINE

Implement a graph-based representation of the metro network.

Each station is a graph node.

Each connection between stations is an edge.

Use NetworkX initially, with a separate routing interface so that custom algorithms can also be implemented.

Required features:

- Load metro stations from PostgreSQL.
- Load station connections.
- Construct an adjacency graph.
- Identify interchange stations.
- Calculate route distances.
- Calculate travel time.
- Calculate the number of interchanges.
- Support multiple lines.
- Handle unavailable connections gracefully.

Implement:

1. Dijkstra's Algorithm.
2. A* Search Algorithm.
3. Weighted multi-criteria route planning.

Route cost:

C = w1*T + w2*W + w3*X + w4*D

Where:

T = Travel time
W = Waiting time
X = Interchange penalty
D = Distance

All weights must be configurable.

Do not assume the geographically shortest route is always the fastest.

---

# 8. PASSENGER DEMAND ANALYTICS

Build a demand analysis engine.

Features:

- Hourly passenger demand.
- Daily passenger demand.
- Station-wise passenger entries.
- Station-wise passenger exits.
- Peak-hour identification.
- Weekday versus weekend comparison.
- Corridor-wise demand analysis.
- Historical demand trends.

Use Pandas and NumPy.

Generate visualizations using Recharts in the frontend.

Support filters:

- Station.
- Metro line.
- Date range.
- Time range.
- Weekday/weekend.

Ensure aggregation does not double-count passenger records.

---

# 9. MACHINE LEARNING DEMAND PREDICTION

Create a dedicated ML module.

## 9.1 Features

- Station ID.
- Hour.
- Day of week.
- Month.
- Historical passenger entries.
- Historical passenger exits.
- Lagged demand.
- Rolling average demand.
- Weekend indicator.
- Holiday indicator, only where verified.

## 9.2 Models

Implement:

1. Moving Average baseline.
2. Linear Regression.
3. Random Forest Regressor.
4. Gradient Boosting Regressor.

## 9.3 Training Pipeline

- Load cleaned historical data.
- Perform exploratory analysis.
- Handle missing data.
- Create time-based features.
- Split data chronologically.
- Train models.
- Evaluate models.
- Save the best model.
- Save model metadata.
- Provide prediction functions.

## 9.4 Evaluation

Calculate:

- MAE.
- RMSE.
- R².

Prevent data leakage.

Do not randomly mix future and past observations when evaluating forecasting performance.

Use time-series validation.

If the available historical dataset is too small, report the limitation and use an appropriate baseline rather than claiming reliable forecasting accuracy.

---

# 10. CONGESTION DETECTION ENGINE

Create a congestion estimation module.

Estimate passenger load where sufficient passenger flow and capacity information is available.

Load ratio:

Load Ratio = Estimated Passenger Load / Usable Passenger Capacity

Configurable demonstration thresholds:

- Below 0.50: Low
- 0.50–0.75: Moderate
- 0.75–0.90: High
- Above 0.90: Critical

These are prototype assumptions, not official BMRCL thresholds.

Features:

- Station-wise demand classification.
- Segment-wise estimated load.
- Peak-hour identification.
- High-demand station alerts.
- Historical congestion trends.
- Congestion heatmaps.

Clearly distinguish measured passenger counts from estimated train occupancy.

Do not infer train occupancy directly from station entries without accounting for exits, passenger transfers, direction and available capacity data.

---

# 11. TRAIN FREQUENCY OPTIMIZATION

This is the primary optimization module.

Objective:

Recommend an appropriate number of trains per hour based on predicted passenger demand.

Initial formula:

N = ceil(P / (C * L))

Where:

P = Passenger demand per hour
C = Usable passenger capacity per train
L = Target load factor
N = Required trains per hour

Headway:

H = 60 / N

Where H is the interval between trains in minutes.

Make the following configurable:

- Train capacity.
- Target load factor.
- Maximum available trains.
- Minimum and maximum headway.
- Service operating hours.
- Minimum required service frequency.
- Available fleet.

Implement an initial frequency calculation.

Then implement a constrained optimization model using OR-Tools or Linear Programming.

Objective function:

Minimize:

Total passenger waiting cost
+ Overcrowding penalty
+ Operating cost

Subject to:

- Available fleet constraints.
- Minimum service frequency.
- Maximum service frequency.
- Minimum headway.
- Maximum headway.
- Operating-hour restrictions.
- Resource constraints.

Do not create impossible schedules.

The optimizer must explain why it recommends each frequency.

---

# 12. TRAIN SCHEDULE OPTIMIZATION

Implement a separate schedule optimization engine.

Use Google OR-Tools CP-SAT.

Requirements:

- Allocate train departures across time slots.
- Respect minimum headways.
- Respect maximum fleet availability.
- Maintain service throughout operating hours.
- Account for estimated demand.
- Avoid unrealistic timetable changes.
- Support baseline and optimized scenarios.

Use a configurable time-slot duration.

Store optimization inputs, assumptions and outputs.

Provide a clear explanation of every constraint and optimization objective.

For the first version, implement frequency optimization before advanced timetable optimization.

---

# 13. ROUTE PLANNER

Build a passenger-facing route planner.

Features:

- Source station selection.
- Destination station selection.
- Searchable station dropdowns.
- Best route recommendation.
- Alternative route suggestions.
- Estimated journey time.
- Interchange information.
- Distance information.
- Station-by-station journey.
- Map visualization.

Route results must come from the backend routing engine.

The frontend must not independently invent route results.

---

# 14. FASTAPI BACKEND

Create REST API endpoints.

Stations:

GET /api/stations
GET /api/stations/{station_id}

Metro lines:

GET /api/lines
GET /api/lines/{line_id}

Network:

GET /api/network

Routes:

GET /api/routes?source=ID&destination=ID

Demand:

GET /api/demand
GET /api/demand/station/{station_id}

Predictions:

GET /api/predictions
GET /api/predictions/station/{station_id}

Congestion:

GET /api/congestion

Optimization:

POST /api/optimization/run
GET /api/optimization
GET /api/optimization/{run_id}

Analytics:

GET /api/analytics/summary
GET /api/analytics/comparison

Authentication:

POST /api/auth/register
POST /api/auth/login
GET /api/auth/me

Use Pydantic schemas.

Implement:

- Request validation.
- Response validation.
- Proper HTTP status codes.
- Centralized exception handling.
- Logging.
- Database session management.
- CORS configuration.
- Background jobs for longer optimization tasks.

Use asynchronous endpoints where they provide genuine benefits. Do not block the event loop with CPU-intensive ML or optimization work.

Document all endpoints using FastAPI Swagger.

---

# 15. FRONTEND IMPLEMENTATION

Build a polished React dashboard.

Design direction:

- Professional urban transportation control platform.
- Modern and minimal interface.
- Dark navy or light neutral theme.
- Clear typography.
- Consistent spacing.
- Responsive layouts.
- Interactive charts.
- Real metro network map.

Create these pages.

## 15.1 Landing Page

- Project introduction.
- System capabilities.
- Metro network overview.
- Navigation to passenger and admin platforms.

## 15.2 Passenger Dashboard

- Metro station search.
- Route planner.
- Estimated travel time.
- Alternative routes.
- Metro map.
- Demand and congestion indicators.

## 15.3 Admin Dashboard

KPI cards:

- Total stations.
- Total metro lines.
- Historical passenger demand.
- High-demand stations.
- Latest optimization runs.

## 15.4 Metro Network Map

- Interactive station markers.
- Metro line visualization.
- Station labels.
- Interchange highlighting.
- Route highlighting.

Use actual station coordinates.

## 15.5 Demand Analytics

- Hourly demand chart.
- Daily demand chart.
- Station-wise demand chart.
- Line-wise comparison.
- Peak-hour visualization.
- Date and station filters.

## 15.6 Prediction Dashboard

- Forecasted passenger demand.
- Actual versus predicted chart.
- Model performance metrics.
- Station-wise forecast.
- Forecast horizon selection.

## 15.7 Congestion Dashboard

- Station-wise estimated congestion.
- Segment-level load visualization.
- Congestion alerts.
- Historical comparisons.

## 15.8 Optimization Center

Allow administrators to:

- Select a metro line.
- Select a time period.
- Configure train capacity.
- Configure target load factor.
- Configure fleet availability.
- Start optimization.
- View recommendations.
- Compare baseline and optimized scenarios.

## 15.9 Reports

- Export optimization results.
- Export analytics as CSV.
- Display model evaluation.
- Display data source information.
- Generate a project summary.

---

# 16. ADVANCED PYTHON REQUIREMENTS

The project must demonstrate actual use of Advanced Python concepts.

Implement the following:

## Object-Oriented Programming

Create classes for:

- Station.
- MetroLine.
- MetroNetwork.
- RidershipRecord.
- DemandPredictor.
- CongestionAnalyzer.
- FrequencyOptimizer.
- ScheduleOptimizer.

## Abstract Classes

Use ABC and abstractmethod to define reusable optimizer and routing interfaces.

## Design Patterns

Implement:

- Strategy Pattern for routing algorithms.
- Repository Pattern for database operations.
- Factory Pattern for selecting prediction models.
- Service Layer for business logic.

## Decorators

Implement custom decorators for:

- Execution-time measurement.
- Logging.
- Caching where appropriate.

## Generators and Iterators

Use generators for processing large datasets in batches.

## Multithreading and Multiprocessing

Demonstrate appropriate parallel processing for independent workloads.

Do not introduce unnecessary concurrency into simple operations.

## Asynchronous Programming

Use async/await for concurrent I/O-bound API and external data operations.

## Exception Handling

Create custom exceptions for:

- Invalid station.
- Invalid route.
- Missing dataset.
- Database failure.
- Prediction failure.
- Optimization failure.

## File Handling

Support:

- CSV.
- JSON.
- Parquet.
- GTFS files.

## Testing

Write automated tests for all major modules.

These features must be implemented in real application code, not merely mentioned in documentation.

---

# 17. PERFORMANCE ANALYTICS

Compare baseline and optimized scenarios.

Metrics:

- Average waiting time.
- Estimated passenger load ratio.
- Passenger demand served.
- Number of trains required.
- Train utilization.
- Average journey time.
- Estimated operating cost.

Percentage improvement:

Improvement (%) = ((Baseline - Optimized) / Baseline) * 100

For metrics where higher is better, use an appropriate reverse comparison.

Every comparison must use the same demand scenario and operating assumptions.

Clearly label simulated optimization outputs.

Never claim actual operational savings or real-world improvements without real operational validation.

---

# 18. SECURITY AND RELIABILITY

Implement:

- Password hashing.
- JWT authentication.
- Role-based authorization.
- Admin and passenger permissions.
- Environment-based configuration.
- Input validation.
- SQL injection protection through ORM usage.
- Error logging.
- Database transaction handling.
- Secure CORS configuration.

Do not expose secrets in source code.

Create .env.example with placeholder variables.

---

# 19. TESTING STRATEGY

Use Pytest for backend testing.

Test:

1. Station loading.
2. Metro graph construction.
3. Dijkstra routing.
4. A* routing.
5. Interchange handling.
6. Ridership data processing.
7. Prediction training.
8. Prediction evaluation.
9. Congestion calculations.
10. Frequency calculations.
11. Scheduling constraints.
12. Optimization result persistence.
13. API endpoints.
14. Database operations.

Add integration tests to verify that the modules work together.

For optimization, test that every generated schedule respects the configured operational constraints.

For machine learning, test with held-out chronological records.

---

# 20. IMPLEMENTATION PHASES

Antigravity must follow the implementation phases in order.

## PHASE 1: Project Initialization

- Inspect the development environment.
- Create the repository structure.
- Initialize the backend.
- Initialize the frontend.
- Configure Python dependencies.
- Configure React dependencies.
- Create environment configuration.
- Create README and documentation files.
- Verify both applications start.

Deliverable: Running project skeleton.

## PHASE 2: Data Collection and Processing

- Identify public Namma Metro datasets.
- Download accessible datasets.
- Inspect schemas.
- Validate data.
- Clean datasets.
- Normalize station IDs.
- Create import scripts.
- Record dataset provenance.
- Save processed datasets.

Deliverable: Validated data pipeline.

## PHASE 3: Database and Network Engine

- Configure PostgreSQL.
- Create SQLAlchemy models.
- Create Alembic migrations.
- Import stations.
- Import lines.
- Import connections.
- Build the metro graph.
- Implement Dijkstra.
- Implement A*.
- Test routes.

Deliverable: Working network engine.

## PHASE 4: Demand Analytics

- Process ridership.
- Calculate hourly demand.
- Calculate station-wise demand.
- Identify peak periods.
- Create analytical endpoints.
- Validate aggregation results.

Deliverable: Demand analytics engine.

## PHASE 5: Machine Learning

- Create preprocessing pipeline.
- Engineer features.
- Train baseline models.
- Train Random Forest.
- Train Gradient Boosting.
- Evaluate models.
- Save the selected model.
- Implement prediction endpoints.

Deliverable: Demand prediction engine.

## PHASE 6: Congestion Detection

- Calculate passenger flow estimates.
- Apply capacity assumptions.
- Estimate segment-level congestion.
- Generate congestion classifications.
- Create congestion endpoints.

Deliverable: Congestion detection engine.

## PHASE 7: Frequency Optimization

- Implement the initial frequency formula.
- Configure train capacity.
- Configure load factor.
- Configure fleet constraints.
- Implement OR-Tools optimization.
- Generate recommendations.
- Store optimization runs.
- Compare baseline and optimized outputs.

Deliverable: Train frequency optimization engine.

## PHASE 8: Schedule Optimization

- Model departure variables.
- Define time slots.
- Define fleet constraints.
- Define headway constraints.
- Create the optimization objective.
- Run CP-SAT.
- Validate generated schedules.

Deliverable: Scheduling engine.

## PHASE 9: Backend Integration

- Create all API routes.
- Integrate services.
- Connect prediction models.
- Connect optimization modules.
- Implement authentication.
- Implement background jobs.
- Test API responses.

Deliverable: Complete backend API.

## PHASE 10: Frontend Development

- Build the landing page.
- Build the passenger dashboard.
- Build the route planner.
- Build the metro map.
- Build the admin dashboard.
- Build analytics pages.
- Build prediction visualizations.
- Build the optimization center.
- Integrate backend APIs.

Deliverable: Complete frontend.

## PHASE 11: Integration and Testing

- Run frontend and backend together.
- Test database operations.
- Test API integration.
- Test data processing.
- Test prediction accuracy.
- Test routing.
- Test optimization constraints.
- Fix errors.
- Test complete workflows.

Deliverable: Fully integrated application.

## PHASE 12: Documentation and Submission

Create:

- README.md
- IMPLEMENTATION.md
- architecture.md
- database.md
- algorithms.md
- api_documentation.md
- dataset_sources.md
- testing.md

Prepare:

- Project report.
- ER diagram.
- Architecture diagram.
- Data flow diagram.
- Algorithm explanations.
- Screenshots.
- Testing results.
- Final presentation.

Deliverable: Submission-ready METROFLOW.

---

# 21. DEVELOPMENT RULES FOR ANTIGRAVITY

Follow these rules throughout implementation.

1. Do not generate the entire application in one unverified step.

2. Complete one phase at a time.

3. Before implementing a module, inspect the existing repository.

4. Never overwrite working files without checking their contents.

5. Maintain the proposed modular architecture.

6. Write reusable functions and classes.

7. Use type hints where appropriate.

8. Include docstrings for important functions.

9. Avoid unnecessary code duplication.

10. Do not hardcode metro network information into React components.

11. Store station and route information in the database.

12. All frontend data must come from backend APIs.

13. Never fabricate real-world datasets.

14. Clearly distinguish historical, estimated and simulated information.

15. Use configuration files instead of hardcoding parameters.

16. Write tests while implementing each module.

17. Run tests after significant changes.

18. Fix errors before proceeding to dependent phases.

19. Maintain requirements.txt and package.json.

20. Update documentation as the project develops.

21. Do not leave critical functions as empty placeholders or unimplemented pass statements.

22. If an external API or dataset is unavailable, implement a documented fallback and continue without pretending that the external connection works.

23. Never claim successful integration without executing and testing it.

24. Keep the application runnable at every major milestone.

25. Maintain a DEVELOPMENT_PROGRESS.md file recording completed tasks, outstanding tasks, test results and known limitations.

---

# 22. REQUIRED FINAL APPLICATION WORKFLOWS

The completed application must support the following end-to-end workflows.

## Workflow A: Passenger Journey Planning

1. Passenger opens the application.
2. Selects source station.
3. Selects destination station.
4. Backend calculates possible routes.
5. System compares travel time and interchange count.
6. System displays the recommended route.
7. Passenger views the journey on the metro map.

## Workflow B: Demand Analysis

1. Administrator opens analytics.
2. Selects a station or line.
3. Selects a date range.
4. System retrieves historical ridership.
5. System calculates demand patterns.
6. System displays peak hours and station comparisons.

## Workflow C: Demand Prediction

1. Administrator selects a station.
2. Selects a forecast horizon.
3. Prediction engine loads the trained model.
4. Model generates demand estimates.
5. System displays predictions and model metrics.

## Workflow D: Train Frequency Optimization

1. Administrator selects a metro line.
2. Selects an operating time period.
3. System retrieves historical or predicted demand.
4. Administrator configures fleet and capacity assumptions.
5. Optimization engine calculates the recommended frequency.
6. System validates constraints.
7. System displays recommended headways.
8. System compares baseline and optimized scenarios.
9. Administrator can save the optimization run.

## Workflow E: Scenario Comparison

1. Administrator selects a baseline scenario.
2. Administrator selects an optimized scenario.
3. System compares waiting time, load ratio, train frequency and estimated operating cost.
4. System generates a comparison report.
5. Report can be exported.

---

# 23. FINAL ACCEPTANCE CRITERIA

The project is complete only when:

- The backend starts successfully.
- The frontend starts successfully.
- PostgreSQL is connected.
- Real station and line information is imported.
- Historical ridership data can be queried.
- Metro network graph is constructed.
- Route planning works.
- Demand analytics work.
- Prediction models train and evaluate.
- Congestion estimation works with documented assumptions.
- Frequency optimization produces feasible recommendations.
- Schedule optimization respects constraints.
- Admin dashboard displays actual backend results.
- Passenger platform works.
- API documentation is available.
- Automated tests pass.
- Data sources are documented.
- Known limitations are documented.
- The application can be demonstrated from beginning to end.

---

# 24. FINAL INSTRUCTIONS

Build METROFLOW as a complete, functional, well-structured Advanced Python Programming project.

Prioritize correctness, modularity, explainability and actual working functionality over visual appearance alone.

Start with PHASE 1.

First inspect the available development environment and create the repository structure.

Then implement the project step by step.

After completing every phase:

1. Explain what was implemented.
2. List the files created or modified.
3. Run the relevant tests.
4. Report test results.
5. Document known limitations.
6. Update DEVELOPMENT_PROGRESS.md.
7. Identify the next phase.

Do not skip phases.

Do not generate fake dataset results.

Do not stop after producing frontend mockups.

The ultimate objective is a working Python-powered metro transportation optimization platform that demonstrates advanced Python programming, data engineering, machine learning, graph algorithms and mathematical optimization.

**PROJECT: METROFLOW**

*Making urban metro transportation smarter through data, algorithms and optimization.*
