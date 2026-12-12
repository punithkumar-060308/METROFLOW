"""Train departure schedule optimization engine using MILP over discrete time slots."""

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from app.core.frequency_optimizer import OptimizerBase
from app.utils.decorators import measure_execution_time
from app.utils.exceptions import OptimizationFailureError


@dataclass(frozen=True)
class ScheduleConfig:
    """Configurable timetable slot and operational constraints."""

    slot_duration_minutes: int = 5
    min_headway_minutes: int = 5
    max_headway_minutes: int = 20
    max_available_trains: int = 20
    round_trip_minutes: int = 90
    operating_start_hour: int = 5
    operating_end_hour: int = 23


class ScheduleOptimizer(OptimizerBase):
    """Allocates discrete train departures across time slots respecting headway & fleet limits."""

    @measure_execution_time
    def optimize(
        self,
        hourly_target_trains: dict[int, int],
        config: ScheduleConfig | None = None,
    ) -> dict[str, Any]:
        """Solve slot-level binary departure schedule matching hourly targets."""
        cfg = config or ScheduleConfig()
        if cfg.slot_duration_minutes <= 0 or 60 % cfg.slot_duration_minutes != 0:
            raise OptimizationFailureError("slot_duration_minutes must evenly divide 60")

        slots_per_hour = 60 // cfg.slot_duration_minutes
        hours = sorted(hourly_target_trains.keys())
        if not hours:
            raise OptimizationFailureError("hourly_target_trains cannot be empty")

        total_slots = len(hours) * slots_per_hour
        min_gap_slots = max(1, cfg.min_headway_minutes // cfg.slot_duration_minutes)
        max_gap_slots = max(min_gap_slots, cfg.max_headway_minutes // cfg.slot_duration_minutes)
        cycle_slots = max(1, cfg.round_trip_minutes // cfg.slot_duration_minutes)

        # Variables: x_s in {0, 1} (departure in slot s), plus deviation slack per hour (s_h+, s_h-)
        n_hours = len(hours)
        n_vars = total_slots + 2 * n_hours

        c_obj = np.zeros(n_vars, dtype=float)
        # Small preference for evenly spaced departures; high penalty for deviating from hourly target
        c_obj[:total_slots] = 1.0
        c_obj[total_slots:] = 50.0

        rows_A: list[np.ndarray] = []
        lbs: list[float] = []
        ubs: list[float] = []

        # 1. Hourly target matching: sum(x_s in hour h) + s_h- - s_h+ == target_h
        for h_idx, h in enumerate(hours):
            row = np.zeros(n_vars, dtype=float)
            s_start = h_idx * slots_per_hour
            row[s_start : s_start + slots_per_hour] = 1.0
            row[total_slots + 2 * h_idx] = 1.0      # under-supply slack
            row[total_slots + 2 * h_idx + 1] = -1.0 # over-supply slack
            target = float(hourly_target_trains[h])
            rows_A.append(row)
            lbs.append(target)
            ubs.append(target)

        # 2. Minimum headway constraint: in any window of min_gap_slots, at most 1 departure
        if min_gap_slots > 1:
            for s in range(total_slots - min_gap_slots + 1):
                row = np.zeros(n_vars, dtype=float)
                row[s : s + min_gap_slots] = 1.0
                rows_A.append(row)
                lbs.append(0.0)
                ubs.append(1.0)

        # 3. Maximum headway constraint: in any window of max_gap_slots, at least 1 departure
        for s in range(total_slots - max_gap_slots + 1):
            row = np.zeros(n_vars, dtype=float)
            row[s : s + max_gap_slots] = 1.0
            rows_A.append(row)
            lbs.append(1.0)
            ubs.append(float(max_gap_slots))

        # 4. Fleet availability: in any round-trip cycle window, departures <= max_available_trains
        for s in range(total_slots - cycle_slots + 1):
            row = np.zeros(n_vars, dtype=float)
            row[s : s + cycle_slots] = 1.0
            rows_A.append(row)
            lbs.append(0.0)
            ubs.append(float(cfg.max_available_trains))

        integrality = np.zeros(n_vars, dtype=int)
        integrality[:total_slots] = 1

        ub_vec = np.full(n_vars, np.inf, dtype=float)
        ub_vec[:total_slots] = 1.0

        res = milp(
            c=c_obj,
            integrality=integrality,
            bounds=Bounds(lb=0.0, ub=ub_vec),
            constraints=LinearConstraint(np.vstack(rows_A), lbs, ubs),
        )
        if not res.success:
            raise OptimizationFailureError(f"Schedule MILP failed: {res.message}")

        departures: list[dict[str, Any]] = []
        departure_slot_indices: list[int] = []
        for s in range(total_slots):
            if res.x[s] > 0.5:
                departure_slot_indices.append(s)
                h = hours[s // slots_per_hour]
                m = (s % slots_per_hour) * cfg.slot_duration_minutes
                departures.append({"hour": h, "minute": m, "departure_time": f"{h:02d}:{m:02d}"})

        # Verify realized headways
        gaps = [
            (departure_slot_indices[i + 1] - departure_slot_indices[i]) * cfg.slot_duration_minutes
            for i in range(len(departure_slot_indices) - 1)
        ]

        return {
            "status": "completed",
            "is_simulated": True,
            "slot_duration_minutes": cfg.slot_duration_minutes,
            "total_departures": len(departures),
            "departures": departures,
            "realized_min_headway_minutes": min(gaps) if gaps else None,
            "realized_max_headway_minutes": max(gaps) if gaps else None,
            "constraints_explanation": {
                "min_headway": f"At most 1 departure per {cfg.min_headway_minutes} min window.",
                "max_headway": f"At least 1 departure per {cfg.max_headway_minutes} min window.",
                "fleet_limit": f"At most {cfg.max_available_trains} active departures per {cfg.round_trip_minutes} min round-trip cycle.",
            },
        }
