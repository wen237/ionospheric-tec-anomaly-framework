"""UTC ownership and native temporal resolution shared by GIM workflows.

Validation always precedes endpoint exclusion. No interpolation is performed.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np


@dataclass(frozen=True)
class DailyCadence:
    cadence_hours: int
    samples_per_day: int
    endpoint_excluded: bool


def validate_daily_epochs(epochs, *, require_endpoint=False):
    """Validate a complete owned UTC day, optionally with next-day midnight."""
    a = np.asarray(epochs)
    if a.ndim != 1 or a.dtype.kind != "M" or len(a) not in (12, 13, 24, 25):
        raise ValueError("Daily UTC epochs must contain 12/13 two-hourly or 24/25 hourly timestamps")
    if np.isnat(a).any() or not np.array_equal(a, a.astype("datetime64[s]").astype(a.dtype)):
        raise ValueError("Daily UTC timestamps must be finite whole seconds")
    a = a.astype("datetime64[s]")
    cadence = 2 if len(a) in (12, 13) else 1
    owned = 24 // cadence
    if a[0] != a[0].astype("datetime64[D]"):
        raise ValueError("Daily GIM epochs must begin at 00:00 UTC")
    expected = a[0] + np.arange(len(a)) * np.timedelta64(cadence, "h")
    if not np.array_equal(a, expected):
        label = "hourly" if cadence == 1 else "two-hourly"
        raise ValueError(f"Daily epochs must be consecutive {label} UTC instants, including a valid final epoch")
    endpoint = len(a) == owned + 1
    if require_endpoint and not endpoint:
        raise ValueError("The daily product requires its next-day midnight endpoint")
    return DailyCadence(cadence, owned, endpoint)


def legacy_epochs(times):
    a = np.asarray(times)
    if a.ndim != 2 or a.shape[1] != 6 or a.dtype.kind not in "iuf" or not np.isfinite(a).all() or not np.equal(a, np.floor(a)).all():
        raise ValueError("Legacy UTC timestamps require an integer (epochs,6) array")
    return np.array([datetime(*map(int, row)) for row in a], dtype="datetime64[s]")


def native_provenance(cadence_hours, **extra):
    if type(cadence_hours) is not int or cadence_hours not in (1, 2):
        raise ValueError("Native GIM cadence must be one or two hours")
    return dict(cadence_hours=cadence_hours, samples_per_day=24 // cadence_hours,
                temporal_interpolation="none", resolution_origin="original_gim",
                timestamp_convention="UTC", **extra)


def require_native(provenance):
    """Reject known interpolated/historical B+C series at A/D entry points."""
    if provenance is not None:
        if type(provenance) is not dict:
            raise ValueError("Native temporal provenance must be an object")
        expected = native_provenance(provenance.get("cadence_hours"))
        if any(provenance.get(k) != v for k, v in expected.items()):
            raise ValueError("Framework A/D require original native GIM without temporal interpolation")


def observation_units(value):
    """Name native counts as observations while retaining UTC interval durations."""
    names = {"missing_hours": "missing_observations", "explicit_missing_hours": "explicit_missing_observations",
             "outside_analysis_hours": "outside_analysis_observations", "expected_hours": "expected_observations",
             "evidence_hours": "evidence_observations", "unclassifiable_hours": "unclassifiable_observations"}
    if isinstance(value, dict):
        return {names.get(k, k): observation_units(v) for k, v in value.items()}
    if isinstance(value, list):
        return [observation_units(v) for v in value]
    return names.get(value, value) if isinstance(value, str) else value


def align_native_window(start, end, cadence_hours, *, policy="exact_epochs"):
    """Keep requested UTC bounds separate from the native epochs they contain.

    ``within_requested_interval`` is an explicit inclusion rule, not rounding:
    e.g. a two-hourly UTC day ending 23:00 contains its last map at 22:00.
    """
    native_provenance(cadence_hours)
    for t in (start, end):
        if not isinstance(t, datetime) or t.tzinfo is not None or (t.minute, t.second, t.microsecond) != (0, 0, 0):
            raise ValueError("Window bounds must be naive, hour-aligned UTC")
    if start > end or policy not in ("exact_epochs", "within_requested_interval"):
        raise ValueError("Invalid native window bounds or alignment policy")
    on_start, on_end = start.hour % cadence_hours == 0, end.hour % cadence_hours == 0
    if policy == "exact_epochs" and not (on_start and on_end):
        raise ValueError("UTC bounds are not native epochs; declare an explicit alignment policy")
    first = start + timedelta(hours=(-start.hour) % cadence_hours)
    last = end - timedelta(hours=end.hour % cadence_hours)
    if first > last:
        raise ValueError("Requested UTC interval contains no native GIM observations")
    stamp = lambda t: t.strftime("%Y-%m-%dT%H:00:00Z")
    return dict(policy=policy, requested_start_utc=stamp(start), requested_end_utc=stamp(end),
                first_native_epoch_utc=stamp(first), last_native_epoch_utc=stamp(last),
                start_on_native_epoch=on_start, end_on_native_epoch=on_end,
                observation_count=int((last-first)/timedelta(hours=cadence_hours))+1,
                elapsed_hours=int((end-start)/timedelta(hours=1)),
                inclusive_utc_hour_slots=int((end-start)/timedelta(hours=1))+1,
                cadence_hours=cadence_hours)
