# METROFLOW Database Design

Managed via SQLAlchemy 2.0 ORM (`backend/app/models/`) and Alembic (`backend/alembic/`).

## Tables (11)
1. `metro_lines` — `id`, `line_code` (unique), `name`, `color`, `description`
2. `stations` — `id`, `station_code` (unique), `name`, `gtfs_stop_id` (unique), `latitude`, `longitude`, `is_interchange`, `has_rti_code`, `created_at`
3. `line_stations` — `id`, `line_id` (FK), `station_id` (FK), `sequence_number` (`uq_line_station`)
4. `station_connections` — `id`, `from_station_id` (FK), `to_station_id` (FK), `line_id` (FK), `distance_km`, `travel_time_minutes`, `is_interchange`, `data_quality`
5. `ridership` — `id`, `station_id` (FK), `timestamp`, `entries`, `exits`, `source_id` (FK), `data_quality` (`uq_ridership_station_ts`)
6. `train_schedules` — `id`, `line_id` (FK), `service_date`, `service_pattern`, `start_time`, `end_time`, `headway_minutes`, `schedule_type`, `source_id` (FK)
7. `demand_predictions` — `id`, `station_id` (FK), `forecast_timestamp`, `predicted_demand`, `model_version`, `created_at`
8. `optimization_runs` — `id`, `scenario_name`, `status`, `objective_value`, `configuration` (JSON), `created_at`
9. `optimization_results` — `id`, `run_id` (FK), `line_id` (FK), `time_slot`, `recommended_trains_per_hour`, `recommended_headway`, `estimated_waiting_time`, `estimated_load_ratio`
10. `data_sources` — `id`, `source_name`, `source_url`, `license`, `retrieved_at`, `file_name`, `checksum` (unique), `description`
11. `users` — `id`, `username` (unique), `email` (unique), `hashed_password`, `role`, `created_at`
12. `simulation_sessions` — `id`, `session_name`, `status`, `simulation_speed`, `blocked_station_ids` (JSON), `started_at`, `ended_at`, `created_by` (FK)
13. `simulated_trains` — `id`, `session_id` (FK), `train_code`, `line_id` (FK), `current_station_id` (FK), `next_station_id` (FK), `direction`, `status`, `progress`, `dwell_remaining_seconds`, `latitude`, `longitude`, `delay_minutes`, `estimated_load`, `capacity`, `updated_at`
14. `simulation_events` — `id`, `session_id` (FK), `train_id` (FK), `event_type`, `station_id` (FK), `description`, `event_timestamp`, `metadata` (JSON)
15. `scenarios` — `id`, `scenario_name`, `line_id` (FK), `date`, `time_period`, `demand_source`, `demand_multiplier`, `available_fleet`, `train_capacity`, `target_load_factor`, `min_headway`, `max_headway`, `operating_start_hour`, `operating_end_hour`, `status`, `created_by` (FK), `created_at`
16. `scenario_results` — `id`, `scenario_id` (FK), `baseline_frequency`, `optimized_frequency`, `baseline_headway`, `optimized_headway`, `estimated_waiting_time`, `estimated_load_ratio`, `fleet_requirement`, `feasibility_status`, `result_metadata` (JSON), `created_at`
