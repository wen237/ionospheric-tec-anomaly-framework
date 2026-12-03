"""Read-only data bridge from validated modern GIM daily series to workflows.

No analysis, interpolation, time substitution, or unit conversion occurs here.
The source series owns each day's native UTC maps; next-day midnight is excluded.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from collections.abc import Sequence

import numpy as np

from .modern_gim_series import load_modern_gim_series
from .gim_cadence import align_native_window, native_provenance


@dataclass(frozen=True)
class ModernGIMWindow:
    tec: np.ndarray                 # (observations, 71, 73), TECU, latitude ascending
    timestamps: tuple[datetime, ...]  # naive UTC, inclusive
    lat: np.ndarray
    lon: np.ndarray
    reference_days: int
    window_steps: int
    source_files: tuple[str, ...]
    cadence_hours: int = 1
    temporal_provenance: dict | None = None


def load_modern_gim_window(
    file_paths: Sequence[str | Path],
    start_time: datetime,
    end_time: datetime,
    *,
    reference_days: int = 15,
    alignment_policy: str = "exact_epochs",
) -> ModernGIMWindow:
    """Select reference + analysis native epochs from daily modern NPZ inputs.

    File paths are explicitly supplied; no provider or missing day is guessed.
    """
    series = load_modern_gim_series(file_paths)
    return select_native_window(series, start_time, end_time, reference_days=reference_days,
                                alignment_policy=alignment_policy)


def select_native_window(series, start_time, end_time, *, reference_days=15,
                         alignment_policy="exact_epochs"):
    """Shared selection of reference and target native epochs; never resamples."""
    for name, value in (("start_time", start_time), ("end_time", end_time)):
        if not isinstance(value, datetime):
            raise TypeError(f"{name} must be a datetime.")
        if value.tzinfo is not None or (value.minute, value.second, value.microsecond) != (0, 0, 0):
            raise ValueError(f"{name} must be naive UTC and hour-aligned.")
    if start_time > end_time:
        raise ValueError("start_time must not exceed end_time.")
    if type(reference_days) is not int or reference_days <= 0:
        raise ValueError("reference_days must be a positive integer.")

    cadence = series.cadence_hours
    alignment = align_native_window(start_time, end_time, cadence, policy=alignment_policy)
    first_target = datetime.fromisoformat(alignment["first_native_epoch_utc"].removesuffix("Z"))
    ref_start = first_target - timedelta(days=reference_days)
    wanted = np.arange(
        np.datetime64(ref_start, 's'),
        np.datetime64(end_time + timedelta(hours=1), 's'),
        np.timedelta64(cadence, 'h'),
    )
    if wanted.size == 0:
        raise ValueError("Requested window has no hourly samples.")
    first = np.searchsorted(series.epochs, wanted[0])
    last = first + wanted.size
    if last > len(series.epochs) or not np.array_equal(series.epochs[first:last], wanted):
        raise ValueError("Daily GIM inputs do not cover the complete requested UTC window.")
    timestamps = tuple(ref_start + timedelta(hours=i * cadence) for i in range(wanted.size))
    return ModernGIMWindow(
        tec=series.tec[first:last].copy(),
        timestamps=timestamps,
        lat=series.lat.copy(), lon=series.lon.copy(),
        reference_days=reference_days,
        window_steps=alignment["observation_count"],
        source_files=series.source_files,
        cadence_hours=cadence,
        temporal_provenance=native_provenance(cadence, window_alignment=alignment,
            reference_observations=reference_days * (24 // cadence),
            target_observations=alignment["observation_count"], daily_endpoint_rule="exclude_validated_next_day_midnight"),
    )
