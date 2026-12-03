"""Original-cadence A/D input from explicit modern or legacy daily GIM files.

Legacy tenths-TECU and grid coordinates are converted once. Historical point
series prepared for B+C are intentionally outside this interface.
"""

from pathlib import Path

import numpy as np

from .gim_cadence import legacy_epochs, validate_daily_epochs
from .modern_gim_loader import load_modern_gim_day
from .modern_gim_series import ModernGIMSeries
from .modern_gim_bridge import select_native_window


def load_native_gim_series(file_paths):
    if isinstance(file_paths, (str, bytes, Path)):
        raise TypeError("Supply explicit daily file paths")
    days = []
    for path in file_paths:
        path = Path(path)
        with np.load(path, allow_pickle=False) as z:
            if {"tec", "epochs", "lat", "lon"} <= set(z.files):
                modern = load_modern_gim_day(path)
                epochs, tec, lat, lon = modern.epochs, modern.tec, modern.lat, modern.lon
            else:
                if not {"gim", "gim_time", "gim_lat", "gim_lon"} <= set(z.files):
                    raise ValueError("Original legacy GIM requires embedded UTC and grid coordinates")
                epochs = legacy_epochs(z["gim_time"])
                # Validate the entire time axis before any trimming.
                validate_daily_epochs(epochs)
                raw = np.asarray(z["gim"])
                if raw.shape != (len(epochs) * 71, 73) or raw.dtype.kind not in "iuf":
                    raise ValueError("Legacy GIM shape must match all original epochs and the 71 x 73 grid")
                if np.isinf(raw).any() or np.any(raw < 0):
                    raise ValueError("Invalid raw legacy TEC")
                tec = raw.astype(float).reshape(len(epochs), 71, 73) / 10.0
                tec[(raw.reshape(tec.shape) == 0) | (raw.reshape(tec.shape) == 9999)] = np.nan
                lat, lon = np.asarray(z["gim_lat"], dtype=float), np.asarray(z["gim_lon"], dtype=float)
                if lat.shape == (71,) and np.array_equal(lat, np.linspace(87.5, -87.5, 71)):
                    lat, tec = lat[::-1].copy(), tec[:, ::-1].copy()
        if not np.array_equal(lat, np.linspace(-87.5, 87.5, 71)) or not np.array_equal(lon, np.linspace(-180, 180, 73)):
            raise ValueError("GIM coordinates must describe the original global grid")
        layout = validate_daily_epochs(epochs)
        days.append((epochs[:layout.samples_per_day], tec[:layout.samples_per_day], layout, path.name))
    if not days:
        raise ValueError("At least one daily GIM input is required")
    days.sort(key=lambda d: d[0][0])
    cadence = days[0][2].cadence_hours
    for previous, current in zip(days, days[1:]):
        if current[2].cadence_hours != cadence:
            raise ValueError("Mixed native GIM cadences require separate analyses")
        if current[0][0] != previous[0][0] + np.timedelta64(1, "D"):
            raise ValueError("Daily GIM inputs must cover consecutive unique UTC days")
    return ModernGIMSeries(np.concatenate([d[1] for d in days]), np.concatenate([d[0] for d in days]),
                           np.linspace(-87.5, 87.5, 71), np.linspace(-180, 180, 73),
                           tuple(d[3] for d in days), cadence)


def load_native_gim_window(file_paths, start_time, end_time, *, reference_days=15,
                           alignment_policy="exact_epochs"):
    return select_native_window(load_native_gim_series(file_paths), start_time, end_time,
                                reference_days=reference_days, alignment_policy=alignment_policy)
