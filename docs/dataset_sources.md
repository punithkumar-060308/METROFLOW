# METROFLOW Dataset Sources & Provenance

All datasets used in METROFLOW are sourced from public repositories and Right to Information (RTI) disclosures. No ridership or timetable figures are fabricated.

## 1. Namma Metro GTFS Feed (`Vonter/bmrcl-gtfs`)
- **Repository:** https://github.com/Vonter/bmrcl-gtfs
- **Feed Archive:** `backend/data/raw/gtfs/bmrcl.zip`
- **Contents Used:** `routes.txt`, `stops.txt`, `trips.txt`, `stop_times.txt`, `calendar.txt`
- **Extracted Scope:**
  - `4` Metro Lines (`PURPLE`, `GREEN`, `YELLOW`, `PINK`)
  - `88` parent stations (`location_type == 1`), including `3` interchange stations
  - `91` line-station sequence mappings
  - `174` directed adjacent station connections (Haversine distance in km + median GTFS timetable travel time in minutes)
- **Data Quality Caveat:** Unofficial community-compiled GTFS feed. Intermediate station timings and line schedules (`gtfs_timetable_derived` / `gtfs_unofficial_schedule`) may contain estimates or reflect planned corridors (e.g., Pink Line).
- **Provenance File:** `backend/data/processed/provenance_gtfs.json`

## 2. BMRCL Hourly Ridership (`Vonter/bmrcl-ridership-hourly`)
- **Repository:** https://github.com/Vonter/bmrcl-ridership-hourly
- **Source Origin:** Right to Information (RTI) responses from BMRCL operational reports.
- **Files Used:**
  - `station-hourly.parquet` (92,280 rows — passenger entries)
  - `station-hourly-exits.parquet` (95,616 rows — passenger exits)
  - `station-codes.csv` (95 code-to-name mappings, `;`-delimited)
  - `station-names.csv` (22 legacy-name aliases, `;`-delimited)
- **Date Coverage:** `2025-08-01` to `2025-09-30` (specifically Aug 1–18, 2025 and Sep 1–30, 2025; August 19–31, 2025 is absent from the RTI source).
- **Merged Output (`ridership_hourly.parquet`):**
  - `95,616` rows across `83` unique stations
  - `92,280` rows labeled `verified_rti` (both entries and exits present)
  - `3,336` rows labeled `partial_rti_exits_only` (exits present without matching entries; preserved without silent deletion)
- **Provenance File:** `backend/data/processed/provenance_ridership.json`

## 3. Running the Phase 2 Pipeline
From `backend/`:
```powershell
.\.venv\Scripts\python.exe -m scripts.import_gtfs
.\.venv\Scripts\python.exe -m scripts.import_stations
.\.venv\Scripts\python.exe -m scripts.import_ridership
.\.venv\Scripts\python.exe -m scripts.validate_data
```
