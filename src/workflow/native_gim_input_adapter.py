"""Native A/D preparation independent of B+C scientific selections.

These loaders do not run Framework D, select windows or authorize execution.
"""
from dataclasses import replace

from src.data.native_gim import load_native_gim_window
from src.spatial_verification.gim_loader import SpatialTECData
from src.temporal_anomaly.tec_timeseries import extract_tec_timeseries


def load_temporal_tec_from_native_gim(file_paths, start_time, end_time, *, latitude,
                                     longitude, reference_days=15, alignment_policy="exact_epochs"):
    window = load_native_gim_window(file_paths, start_time, end_time,
        reference_days=reference_days, alignment_policy=alignment_policy)
    series = extract_tec_timeseries(window.tec, window.timestamps, window.lat, window.lon,
                                    latitude=latitude, longitude=longitude)
    return replace(series, temporal_provenance=window.temporal_provenance)


def load_spatial_tec_from_native_gim(file_paths, start_time, end_time, *, reference_days=15,
                                    alignment_policy="exact_epochs"):
    window = load_native_gim_window(file_paths, start_time, end_time,
        reference_days=reference_days, alignment_policy=alignment_policy)
    total = reference_days * (24 // window.cadence_hours) + window.window_steps
    if window.tec.shape != (total, 71, 73):
        raise ValueError("Incomplete native reference or target observations")
    return SpatialTECData(window.tec.reshape(total, 5183).copy(), window.timestamps,
                          24 // window.cadence_hours, reference_days, window.window_steps,
                          window.temporal_provenance)
