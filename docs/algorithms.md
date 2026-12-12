# METROFLOW Algorithms & Optimization

## 1. Multi-Criteria Route Planning (`backend/app/core/routing.py`)
- **Strategies:** `DijkstraRoutingStrategy` and `AStarRoutingStrategy` implementing `RoutingStrategy(ABC)`.
- **State Space:** `(station_id, active_line_id)` so line transfers at interchange stations accurately incur waiting time `W` and interchange penalty `X`.
- **Cost Function:** `C = w1*T + w2*W + w3*X + w4*D`.
- **A* Heuristic:** Admissible Haversine lower bound divided by `1.35 km/min` (~81 km/h) plus `w4 * distance_km`.

## 2. ML Demand Forecasting (`backend/ml/`)
- **Features:** `station_id`, `hour`, `day_of_week`, `month`, `is_weekend`, `is_verified_holiday`, `lag_1h_entries`, `lag_24h_entries`, `lag_1h_exits`, `rolling_mean_3h_entries`, `rolling_mean_24h_entries` (all computed with `.shift(1)` to prevent future leakage).
- **Chronological Split:** First 80% of timestamps (`74,866` rows) for training, held-out last 20% (`18,758` rows) for evaluation.
- **Evaluated Models:**
  - `moving_average`: MAE `277.12`, RMSE `425.86`, R² `0.2345`
  - `linear_regression`: MAE `83.02`, RMSE `154.82`, R² `0.8988`
  - `random_forest`: MAE `58.43`, RMSE `123.05`, R² `0.9361`
  - `gradient_boosting` (selected): MAE `59.74`, RMSE `113.13`, R² `0.9460`

## 3. Frequency & Schedule Optimization (`backend/app/core/`)
- **Formula Baseline:** `N = ceil(P / (C * L))`, `H = 60 / N`.
- **Exact MILP (`FrequencyOptimizer`):** Binary one-hot selection `z_{t,k}` over feasible integer frequencies `k in [min_freq, max_freq]` minimizing waiting cost + overcrowding penalty + operating cost via `scipy.optimize.milp` (HiGHS).
- **Slot Schedule (`ScheduleOptimizer`):** Binary slot departures `x_s` over 5-minute slots enforcing minimum headway, maximum headway, and round-trip fleet availability constraints.
