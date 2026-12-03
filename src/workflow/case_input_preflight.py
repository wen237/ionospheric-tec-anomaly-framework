"""Non-destructive input inspection; no detectors, interpolation or D execution."""

from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np

from src.workflow.scientific_case import load_case, utc, framework_resolution
from src.data.gim_cadence import legacy_epochs, validate_daily_epochs, align_native_window
from src.workflow.space_weather_evidence import metadata


def _pin(path, expected=None):
    path = Path(path)
    pin = dict(identity=path.name, **metadata(path.read_bytes()))
    if expected is not None and {key: pin[key] for key in ("sha256", "size_bytes")} != expected:
        raise ValueError("Input does not match its expected hash/size pin")
    return pin


def preflight_tec_inputs(case, file_paths, *, expected_pins=None):
    case = load_case(case)
    required = case.required_tec_window
    first, last = utc(required["start_utc"]).date(), utc(required["end_utc"]).date()
    expected_days = {first+timedelta(days=i) for i in range((last-first).days+1)}
    resolution = framework_resolution(case, "A")
    entries, seen, blockers, native_blockers = [], set(), [], []
    for path in file_paths:
        path = Path(path)
        before = _pin(path, None if expected_pins is None else expected_pins[path.name])
        with np.load(path, allow_pickle=False) as z:
            names = set(z.files)
            if {"tec", "epochs", "lat", "lon"} <= names:
                from src.data.modern_gim_loader import load_modern_gim_day
                raw_lat = np.array(z["lat"])
                raw_epochs = np.array(z["epochs"])
                tec = np.array(z["tec"])
                row = dict(**before, format="modern_npz", original_shape=list(tec.shape),
                           original_latitude_order="ascending" if np.all(np.diff(raw_lat)>0) else "descending" if np.all(np.diff(raw_lat)<0) else "invalid")
                try:
                    checked = load_modern_gim_day(path)
                    day = date.fromisoformat(str(checked.epochs[0].astype("datetime64[D]")))
                    row.update(hourly_adapter_compatible=checked.cadence_hours == 1, native_spacing_hours=checked.cadence_hours,
                               canonical_grid=True, missing_input_values=int(np.isnan(checked.tec[:24]).sum()))
                    layout = validate_daily_epochs(checked.epochs)
                    row.update(timestamp_contract_valid=True, owned_observations=layout.samples_per_day,
                               endpoint_excluded=layout.endpoint_excluded, epochs=len(checked.epochs))
                except ValueError as exc:
                    day = date.fromisoformat(str(raw_epochs[0].astype("datetime64[D]")))
                    row.update(hourly_adapter_compatible=False, reason=str(exc), canonical_grid=False,
                               native_spacing_hours=None)
            elif {"gim", "gim_time", "gim_lat", "gim_lon"} <= names:
                gim, times, lat, lon = (np.array(z[key]) for key in ("gim", "gim_time", "gim_lat", "gim_lon"))
                if times.ndim != 2 or times.shape[1] != 6 or len(times) < 2 or not np.equal(times, np.floor(times)).all():
                    raise ValueError("Legacy UTC timestamps require an integer (epochs,6) array")
                epochs = legacy_epochs(times)
                stamps = [datetime(*map(int, t)) for t in times]
                day = stamps[0].date()
                steps = {(b-a).total_seconds()/3600 for a,b in zip(stamps, stamps[1:])}
                spacing = next(iter(steps)) if len(steps)==1 else None
                coordinates = (lat.shape==(71,) and lon.shape==(73,) and np.array_equal(lon, np.linspace(-180,180,73))
                               and (np.array_equal(lat, np.linspace(-87.5,87.5,71)) or np.array_equal(lat, np.linspace(87.5,-87.5,71))))
                shape_ok = gim.shape == (len(times)*71,73)
                try:
                    layout = validate_daily_epochs(epochs)
                    stamps_ok = True
                except ValueError:
                    layout, stamps_ok = None, False
                compatible = bool(coordinates and shape_ok and stamps_ok and spacing==1)
                row = dict(**before, format="legacy_npz", original_shape=list(gim.shape), epochs=len(times),
                           native_spacing_hours=spacing, timestamp_contract_valid=stamps_ok,
                           canonical_grid=bool(coordinates), original_latitude_order="ascending" if np.all(np.diff(lat)>0) else "descending",
                           hourly_adapter_compatible=compatible, raw_missing_sentinels=int(np.count_nonzero((gim==0)|(gim==9999))),
                           nonfinite_raw_values=int(np.count_nonzero(~np.isfinite(gim))), negative_raw_values=int(np.count_nonzero(gim<0)),
                           infinite_raw_values=int(np.isinf(gim).sum()),
                           source_scale="Legacy reader divides raw TEC by ten and masks zero/9999; no conversion performed by preflight",
                           orientation="Explicit Legacy latitude convention; no Modern north-south flip is applied")
                row.update(owned_observations=None if layout is None else layout.samples_per_day,
                           endpoint_excluded=False if layout is None else layout.endpoint_excluded,
                           shape_valid=shape_ok)
                if not compatible:
                    row["reason"] = "Native cadence/grid does not meet the existing hourly adapter contract; no interpolation authorized"
            else:
                raise ValueError("Unsupported daily TEC field contract")
        row["native_adapter_compatible"] = bool(row.get("timestamp_contract_valid") and row["canonical_grid"]
            and row.get("shape_valid", True) and row["native_spacing_hours"] == resolution["cadence_hours"]
            and not row.get("negative_raw_values", 0) and not row.get("infinite_raw_values", 0))
        if not row["native_adapter_compatible"]:
            native_blockers.append(dict(identity=path.name, reason="Original timestamps, grid, data or cadence do not match this case"))
        if not row["hourly_adapter_compatible"] and "reason" not in row:
            row["reason"] = "Native two-hourly GIM belongs to the native adapter, without interpolation"
        if day in seen:
            raise ValueError("Duplicate owning UTC day")
        seen.add(day)
        row["owning_date_utc"] = day.isoformat()
        if _pin(path) != before:
            raise ValueError("Input changed during preflight")
        entries.append(row)
        if not row["hourly_adapter_compatible"]:
            blockers.append(dict(identity=path.name, reason=row["reason"]))
    missing = sorted(d.isoformat() for d in expected_days-seen)
    unexpected = sorted(d.isoformat() for d in seen-expected_days)
    start, end = (utc(case.to_dict()["temporal"][key]).replace(tzinfo=None) for key in ("start_utc", "end_utc"))
    alignment = align_native_window(start, end, resolution["cadence_hours"], policy=resolution["alignment_policy"])
    return dict(record_type="case_tec_input_preflight", schema_version=2, case_id=case.case_id,
                case_configuration_sha256=case.sha256, required_window=required, required_daily_files=len(expected_days),
                inspected_files=entries, missing_owning_dates=missing, unexpected_owning_dates=unexpected,
                blockers=native_blockers, hourly_adapter_blockers=blockers,
                ready_for_existing_hourly_adapter=bool(entries and not missing and not unexpected and not blockers),
                ready_for_native_adapter=bool(entries and not missing and not unexpected and not native_blockers),
                native_blockers=native_blockers, framework_resolution=resolution, window_alignment=alignment,
                reference_observations=case.to_dict()["rolling_reference"]["days"] * resolution["samples_per_day"],
                target_observations=alignment["observation_count"],
                excluded_daily_endpoints=sum(bool(row.get("endpoint_excluded")) for row in entries),
                source_pin_verification="computed and rechecked; expected pins matched" if expected_pins is not None else "computed and rechecked; original-source authenticity not established",
                detector_executed=False, framework_d_execution="not_performed", interpolation_performed=False,
                scientific_approval="Preflight is input inspection only; proposed case settings require researcher review")


def preflight_original_history(path, *, start_date, end_date, declared_point, confirmed_reference=None):
    """Inspect original NPY without assigning unverifiable embedded timestamps."""
    before = _pin(path)
    values = np.load(path, allow_pickle=False, mmap_mode="r")
    expected = ((date.fromisoformat(end_date)-date.fromisoformat(start_date)).days+1)*24
    if values.dtype.kind not in "fiu":
        raise ValueError("Original historical TEC must be numeric")
    result = dict(**before, input_shape=list(values.shape), dtype=str(values.dtype), samples=int(values.size),
                  finite_samples=int(np.isfinite(values).sum()), expected_hourly_samples=expected,
                  declared_period=dict(start_date=start_date,end_date=end_date), declared_point=declared_point,
                  size_matches_declared_hourly_period=values.size==expected,
                  embedded_timestamps=False, original_interpolation_history="unknown",
                  point_and_timeline_status="Caller declaration only; filename and length do not verify coordinates, UTC or original sampling cadence",
                  scientific_execution_performed=False)
    if _pin(path) != before:
        raise ValueError("Original historical file changed during preflight")
    if confirmed_reference is not None:
        identity = Path(path).parent.name + "/" + Path(path).name
        if (identity != confirmed_reference["identity"] or before["sha256"] != confirmed_reference["sha256"]
                or before["size_bytes"] != confirmed_reference["size_bytes"]
                or declared_point != confirmed_reference["point"] or values.size != expected
                or start_date+"T00:00:00Z" != confirmed_reference["start_utc"]
                or end_date+"T23:00:00Z" != confirmed_reference["end_utc"]):
            raise ValueError("Original TEC does not match the researcher-confirmed published Framework B source")
        result.update(source_selection="researcher_confirmed_published_framework_b_source",
            confirmed_identity=identity, source_integrity="matched_confirmed_sha256_and_size",
            time_axis_mapping=dict(start_utc=start_date+"T00:00:00Z", end_utc=end_date+"T23:00:00Z",
                cadence_hours=1, mapping="declared_UTC_index_mapping_validated_against_length; no embedded timestamps"),
            point_and_timeline_status="Researcher-confirmed point/period; index mapping length verified; upstream interpolation remains unknown")
    return result


def validate_native_case_inputs(case, file_paths):
    """Exercise shared native A/D preparation, without running either detector."""
    from src.data.native_gim import load_native_gim_window
    from src.temporal_anomaly.tec_timeseries import extract_tec_timeseries
    case = load_case(case)
    paths = list(file_paths)
    report = preflight_tec_inputs(case, paths)
    if not report["ready_for_native_adapter"]:
        raise ValueError("Case inputs failed native GIM preflight")
    d = case.to_dict()
    resolution = framework_resolution(case, "A")
    start,end = (utc(d["temporal"][key]).replace(tzinfo=None) for key in ("start_utc","end_utc"))
    window = load_native_gim_window(paths,start,end,reference_days=d["rolling_reference"]["days"],
        alignment_policy=resolution["alignment_policy"])
    point = extract_tec_timeseries(window.tec,window.timestamps,window.lat,window.lon,**d["tec_inputs"]["point"])
    expected = report["reference_observations"]+report["target_observations"]
    if len(point.tec)!=expected or window.tec.shape!=(expected,71,73):
        raise ValueError("Native preparation returned inconsistent observation counts")
    pins = {r["identity"]:{key:r[key] for key in ("sha256","size_bytes")} for r in report["inspected_files"]}
    for path in paths:
        _pin(path,pins[Path(path).name])
    report.update(native_preparation=dict(total_observations=expected, reference_observations=report["reference_observations"],
        target_observations=window.window_steps, first_epoch_utc=window.timestamps[0].isoformat()+"Z",
        last_epoch_utc=window.timestamps[-1].isoformat()+"Z", framework_a_point=dict(
            requested=d["tec_inputs"]["point"], grid_latitude=point.grid_latitude,grid_longitude=point.grid_longitude,
            finite_observations=int(np.isfinite(point.tec).sum())), framework_d_input_shape=[expected,5183],
        grid_orientation="canonical_ascending_latitude", temporal_provenance=window.temporal_provenance),
        input_hashes_rechecked_after_native_preparation=True,
        remaining_scientific_selections=["Historical catalog/filter/strategy review", "Candidate window selection and boundary review", "EPZ methodology", "Separate authorization for real Framework D"])
    return report
