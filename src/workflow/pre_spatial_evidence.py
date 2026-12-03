"""Scientific summaries and UTC joins from saved case evidence; no D or LLM."""
from datetime import timedelta

from src.workflow.scientific_case import load_case, utc, framework_threshold, framework_resolution
from src.workflow.window_planning import _temporal, aggregate_temporal_days
from src.workflow.space_weather_evidence import (
    INDICES, describe_export_cadence, validate_space_weather_report,
)
from src.workflow.window_sensitivity import utc_epoch, utc_string


def build_temporal_case_summary(case, temporal):
    """Summarize the existing A classifications without rerunning its detector."""
    case = load_case(case)
    d = case.to_dict()
    temporal = _temporal(temporal)
    expected = dict(reference_days=d["rolling_reference"]["days"],threshold_multiplier=framework_threshold(case,"A"),
                    min_reference_samples=d["rolling_reference"]["min_samples"])
    if temporal["case_id"] != case.case_id or temporal["parameters"] != expected:
        raise ValueError("Temporal evidence differs from the configured A threshold/reference/sample parameters")
    if {k:temporal["analysis"][k] for k in ("start_utc","end_utc")} != {k:d["temporal"][k] for k in ("start_utc","end_utc")}:
        raise ValueError("Temporal summary requires the declared case UTC coverage")
    rows = temporal.get("observations",temporal.get("hourly",[]))
    cadence = temporal.get("temporal_resolution",{}).get("cadence_hours",1)
    if cadence != framework_resolution(case,"A")["cadence_hours"]:
        raise ValueError("Temporal evidence differs from the case native cadence")
    values = [r["observed"] for r in rows if r["observed"] is not None]
    runs, current = [], None
    for row in rows:
        polarity = row["anomaly_code"] if row["classification"] in ("positive","negative") else 0
        previous = None if current is None else utc(current["last_native_epoch_utc"])
        if not polarity or current is None or current["polarity"]!=polarity or utc(row["timestamp_utc"])-previous != timedelta(hours=cadence):
            current = None
            if polarity:
                current = dict(polarity=polarity,first_native_epoch_utc=row["timestamp_utc"],
                    last_native_epoch_utc=row["timestamp_utc"],observation_count=0,elapsed_hours=0)
                runs.append(current)
        if current is not None:
            current["last_native_epoch_utc"] = row["timestamp_utc"]
            current["observation_count"] += 1
            current["elapsed_hours"] = int((utc(current["last_native_epoch_utc"])-utc(current["first_native_epoch_utc"])).total_seconds()/3600)
    daily = aggregate_temporal_days(temporal)
    for day in daily:
        day["relative_day_to_event_UTC_date"] = (utc(day["date_utc"]+"T00:00:00Z").date()-utc(d["event"]["time_utc"]).date()).days
    location = temporal["location"]
    if location is None:
        raise ValueError("Case temporal evidence requires a traceable analysis point")
    if {key:location["requested_"+key] for key in ("latitude","longitude")} != d["tec_inputs"]["point"]:
        raise ValueError("Temporal analysis point differs from the configured point")
    return dict(record_type="case_temporal_scientific_summary",schema_version=1,case_id=case.case_id,
        case_configuration_sha256=case.sha256,analysis=temporal["analysis"],parameters=temporal["parameters"],
        temporal_resolution=temporal.get("temporal_resolution"),counts=temporal["counts"],
        locations=dict(event_epicenter={k:d["event"][k] for k in ("latitude","longitude")},
            configured_analysis_point=d["tec_inputs"]["point"],
            nearest_GIM_grid_center=dict(latitude=location["grid_latitude"],longitude=location["grid_longitude"]),
            historical_B_point=None if d["historical"]["tec_reference"] is None else d["historical"]["tec_reference"].get("point")),
        observed_tec_range=None if not values else dict(minimum=min(values),maximum=max(values),unit="TECU"),
        quality=dict(finite_observed_rows=len(values),missing_native_timestamps=temporal["counts"]["missing_timestamp"],
            unclassifiable_rows=temporal["counts"]["unclassifiable"],minimum_same_time_of_day_reference_samples=temporal["parameters"]["min_reference_samples"],
            exact_per_observation_reference_counts="not stored by the accepted detector result"),
        daily_observations=daily,consecutive_anomaly_observation_runs=runs,
        interpretation="Descriptive A classifications; run endpoints are observed epochs, not approved precursor or spatial windows",
        framework_d_execution="not_performed")


def build_temporal_weather_alignment(case, temporal, weather):
    """Join original A epochs to exact exported UTC weather rows; never fill."""
    case = load_case(case)
    build_temporal_case_summary(case,temporal)  # Check all A settings before attaching a case hash.
    temporal = _temporal(temporal)
    rebuilt = validate_space_weather_report(weather)
    if rebuilt != weather or weather["case_id"] != case.case_id or temporal["case_id"] != case.case_id:
        raise ValueError("Aligned case/weather evidence must have validated case identity")
    for key in ("start_utc","end_utc"):
        if weather["window"][key] != temporal["analysis"][key]:
            raise ValueError("Weather must cover the complete temporal UTC interval")
    lookup = {r["timestamp_utc"]:r for r in weather["rows"]}
    aligned = []
    for row in temporal.get("observations",temporal.get("hourly",[])):
        saved = lookup.get(row["timestamp_utc"])
        indices = {}
        for key in INDICES:
            cadence = weather["resolution"][key]["native_resolution_hours"]
            epoch = utc_epoch(row["timestamp_utc"])
            start = epoch // (cadence*3600) * cadence*3600
            indices[key] = dict(value=None if saved is None else saved["values"][key],
                native_resolution_hours=cadence,export_native_interval_start_utc=utc_string(start),
                export_native_interval_key=key+":"+utc_string(start))
        aligned.append(dict(timestamp_utc=row["timestamp_utc"],observed_tec=row["observed"],
            anomaly_code=row["anomaly_code"],classification=row["classification"],
            weather_source_row_present=saved is not None and saved["source_row_present"],indices=indices))
    return dict(record_type="case_temporal_space_weather_alignment",schema_version=1,case_id=case.case_id,
        case_configuration_sha256=case.sha256,temporal_native_observation_count=len(aligned),
        weather_exported_hourly_rows=len(weather["rows"]),rows=aligned,
        weather_export_cadence=describe_export_cadence(weather),interpolation_performed=False,
        limitations=["Exact exported UTC coincidence does not establish seismic causality or statistical independence.",
            "Repeated Kp/F10.7 interval keys identify export bins, not new measurements at each A epoch.",
            "F10.7 UTC export-day labels do not establish the original physical measurement time."],
        framework_d_execution="not_performed")


def assess_pre_spatial_readiness(evidence):
    """Exercise the existing saved-evidence tools without calling any model."""
    if evidence.mode != "pre_spatial":
        raise ValueError("Readiness assessment requires read-only Pre-Spatial mode")
    calls = ("get_temporal_summary","get_space_weather_summary","get_historical_context","list_candidate_windows")
    results = {name:evidence.call(name,"{}") for name in calls}
    basic = all(results[name]["ok"] for name in calls[:2])
    complete = basic and all(results[name]["ok"] for name in calls[2:])
    return dict(record_type="case_pre_spatial_readiness",schema_version=1,case_id=evidence.case_config.case_id,
        status="ready_for_full_read_only_review" if complete else "ready_for_A_and_weather_review_only" if basic else "not_ready",
        tool_checks={name:dict(ok=r["ok"],error=r.get("error")) for name,r in results.items()},
        evidence_availability=dict(evidence.status),live_llm_execution_authorized=False,
        paid_llm_calls="not_performed",framework_d_execution="not_performed",
        interpretation="Readiness for inspecting saved evidence, not validation of precursors, causal attribution or execution approval")
