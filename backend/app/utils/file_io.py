"""File handling, batching generators, and dataset provenance utilities."""

import hashlib
import json
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from app.utils.exceptions import DataValidationError, MissingDatasetError


def ensure_file_exists(path: Path) -> Path:
    """Verify that a dataset file exists on disk, otherwise raise MissingDatasetError."""
    if not path.exists() or not path.is_file():
        raise MissingDatasetError(f"Required dataset file not found: {path}")
    return path


def compute_sha256(path: Path, chunk_size: int = 65536) -> str:
    """Compute SHA-256 hex digest of a file using streaming chunks."""
    ensure_file_exists(path)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def validate_required_columns(
    df: pd.DataFrame,
    required_columns: list[str],
    dataset_name: str,
) -> None:
    """Ensure all required columns are present in a DataFrame."""
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise DataValidationError(
            f"Dataset '{dataset_name}' is missing required columns: {missing}"
        )


def iter_dataframe_batches(
    df: pd.DataFrame,
    batch_size: int = 5000,
) -> Iterator[pd.DataFrame]:
    """Yield slices of a DataFrame in batches for memory-efficient processing."""
    if batch_size <= 0:
        raise ValueError("batch_size must be a positive integer")
    total_rows = len(df)
    for start in range(0, total_rows, batch_size):
        yield df.iloc[start : start + batch_size]


def create_provenance_record(
    *,
    source_name: str,
    source_url: str,
    license_name: str,
    file_path: Path,
    description: str,
    record_count: int | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Create a structured provenance metadata record for a dataset file."""
    ensure_file_exists(file_path)
    record: dict[str, Any] = {
        "source_name": source_name,
        "source_url": source_url,
        "license": license_name,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "file_name": file_path.name,
        "file_path": str(file_path),
        "checksum_sha256": compute_sha256(file_path),
        "file_size_bytes": file_path.stat().st_size,
        "description": description,
    }
    if record_count is not None:
        record["record_count"] = record_count
    if notes:
        record["notes"] = notes
    return record


def write_json(path: Path, payload: dict[str, Any] | list[Any]) -> Path:
    """Write JSON data with UTF-8 encoding and clean formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    return path


def read_json(path: Path) -> Any:
    """Read JSON data from disk."""
    ensure_file_exists(path)
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
