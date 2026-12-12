import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, it, expect, vi } from "vitest";
import App from "./App";
import OperationsSimulator from "./pages/OperationsSimulator";
import ScenarioLab from "./pages/ScenarioLab";
import * as api from "./services/api";

describe("METROFLOW App, Simulator & Scenario Lab", () => {
  it("renders navigation and Home overview", async () => {
    vi.spyOn(api, "fetchAnalyticsSummary").mockResolvedValue({
      total_stations: 88,
      total_lines: 4,
      total_ridership_records: 95616,
      demand_summary: { peak_hour: 18 },
      high_demand_stations: [],
      latest_optimization_runs: [],
    });
    vi.spyOn(api, "fetchLines").mockResolvedValue([
      { id: 1, line_code: "PURPLE", name: "Purple", color: "#8C2877", description: "Whitefield - Challaghatta" },
    ]);

    render(<App />);
    expect(screen.getByText("METROFLOW")).toBeTruthy();
    expect(await screen.findByText("88")).toBeTruthy();
    expect(await screen.findByText("Purple Line")).toBeTruthy();
  });

  it("renders OperationsSimulator controls and train info panel", async () => {
    vi.spyOn(api, "fetchNetwork").mockResolvedValue({ lines: [], stations: [], edges: [] });
    vi.spyOn(api, "fetchStations").mockResolvedValue([
      { id: 1, station_code: "KGWA", name: "Majestic", latitude: 12.9756, longitude: 77.5728, is_interchange: true },
    ]);
    vi.spyOn(api, "fetchSimulationStatus").mockResolvedValue({
      disclaimer: "SIMULATED OPERATIONS",
      session: { id: 1, status: "paused", blocked_station_ids: [] },
      kpis: { active_trains: 1, running_trains: 1, delayed_trains: 0, disrupted_services: 0 },
      trains: [
        {
          id: 10,
          train_code: "PUR-01",
          line_code: "PURPLE",
          direction: "forward",
          status: "Running",
          current_station_name: "Majestic",
          next_station_name: "Cubbon Park",
          delay_minutes: 0,
          estimated_passenger_load: 420,
          capacity: 1200,
          load_level: "Low",
          latitude: 12.9756,
          longitude: 77.5728,
        },
      ],
      events: [],
    });

    render(
      <MemoryRouter>
        <OperationsSimulator />
      </MemoryRouter>
    );
    expect(screen.getByText("Live Metro Operations Simulator")).toBeTruthy();
    expect(screen.getByText("Start Simulation")).toBeTruthy();
    expect(await screen.findByText("PUR-01")).toBeTruthy();
  });

  it("renders ScenarioLab configuration form and history", async () => {
    vi.spyOn(api, "fetchLines").mockResolvedValue([
      { id: 1, line_code: "PURPLE", name: "Purple", color: "#8C2877" },
    ]);
    vi.spyOn(api, "fetchScenarios").mockResolvedValue([
      {
        id: 1,
        scenario_name: "Saved Peak Scenario",
        line_name: "Purple",
        demand_source: "historical",
        demand_multiplier: 1.2,
        available_fleet: 20,
        train_capacity: 1200,
        status: "completed",
      },
    ]);

    render(
      <MemoryRouter>
        <ScenarioLab />
      </MemoryRouter>
    );
    expect(screen.getByText("What-if Scenario Lab")).toBeTruthy();
    expect(screen.getByText("Run & Save Scenario")).toBeTruthy();
    expect(await screen.findByText("Saved Peak Scenario")).toBeTruthy();
  });
});
