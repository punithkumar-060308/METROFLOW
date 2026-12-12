"""Station name and code normalization utilities for Bengaluru Namma Metro."""

import re
from pathlib import Path

import pandas as pd

from app.utils.file_io import ensure_file_exists

# Canonical code overrides for stations that have multiple legacy codes in RTI data
CANONICAL_CODE_OVERRIDES: dict[str, str] = {
    "Banashankari": "BNSK",
    "Challaghatta": "CLGT",
    "Chickpete": "CHPK",
    "Goraguntepalya": "YPI",
    "Jalahalli": "JLHL",
    "Jayanagar": "JYN",
    "Krishnarajapura": "KRPM",
    "Lalbagh": "LBGH",
    "Mahatma Gandhi Road": "MGRD",
    "Pattanagere": "PATG",
    "Rashtreeya Vidyalaya Road": "RVRD",
    "Vijayanagar": "VJNR",
    "Whitefield (Kadugodi)": "WHTM",
}


def normalize_station_key(name: str) -> str:
    """Normalize a station name to a lowercase alphanumeric key for matching."""
    cleaned = re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


class StationNormalizer:
    """Resolve station names, legacy aliases, and station codes consistently."""

    def __init__(
        self,
        name_to_code: dict[str, str],
        alias_to_canonical_name: dict[str, str],
        canonical_names: dict[str, str],
    ) -> None:
        self._name_to_code = name_to_code
        self._alias_to_canonical_name = alias_to_canonical_name
        self._canonical_names = canonical_names

    @classmethod
    def from_raw_files(
        cls,
        station_codes_path: Path,
        station_names_path: Path,
    ) -> "StationNormalizer":
        """Build a StationNormalizer from station-codes.csv and station-names.csv."""
        ensure_file_exists(station_codes_path)
        ensure_file_exists(station_names_path)

        codes_df = pd.read_csv(station_codes_path, sep=";", dtype=str).fillna("")
        names_df = pd.read_csv(station_names_path, sep=";", dtype=str).fillna("")

        name_to_code: dict[str, str] = {}
        canonical_names: dict[str, str] = {}
        alias_to_canonical_name: dict[str, str] = {}

        for _, row in codes_df.iterrows():
            code = row["code"].strip().upper()
            name = row["name"].strip()
            if not code or not name:
                continue
            key = normalize_station_key(name)
            canonical_names[key] = name
            # Apply deterministic canonical code override when multiple RTI codes exist
            preferred_code = CANONICAL_CODE_OVERRIDES.get(name, code)
            name_to_code.setdefault(key, preferred_code)

        for _, row in names_df.iterrows():
            alt_name = row["alt_name"].strip()
            canonical_name = row["name"].strip()
            if not alt_name or not canonical_name:
                continue
            alias_to_canonical_name[normalize_station_key(alt_name)] = canonical_name

        return cls(
            name_to_code=name_to_code,
            alias_to_canonical_name=alias_to_canonical_name,
            canonical_names=canonical_names,
        )

    def resolve_name(self, raw_name: str) -> str:
        """Resolve a raw or legacy station name to its canonical station name."""
        key = normalize_station_key(raw_name)
        if key in self._alias_to_canonical_name:
            return self._alias_to_canonical_name[key]
        if key in self._canonical_names:
            return self._canonical_names[key]
        return str(raw_name).strip()

    def resolve_code(self, raw_name: str) -> str | None:
        """Resolve a raw station name to its canonical station code, or None if unknown."""
        canonical = self.resolve_name(raw_name)
        key = normalize_station_key(canonical)
        return self._name_to_code.get(key)
