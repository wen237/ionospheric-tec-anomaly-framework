"""Review-only UTC alignment; historical anchors never become windows."""
from datetime import datetime, timedelta, timezone

from src.workflow.window_planning import _temporal


def build_cross_framework_alignment(temporal_evidence, event_time_utc, *, anchors=None):
    temporal = _temporal(temporal_evidence)
    cadence = temporal.get("temporal_resolution", {}).get("cadence_hours", 1)
    event = datetime.fromisoformat(event_time_utc.replace("Z", "+00:00"))
    if event.tzinfo is None or event.utcoffset() != timedelta(0):
        raise ValueError("Cross-framework alignment requires explicit UTC")
    origin = event.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    rows = temporal.get("observations", temporal.get("hourly", []))
    observed = {r["timestamp_utc"]:r for r in rows}
    mapped = []
    for anchor in anchors or []:
        stamp = origin + timedelta(days=anchor["rounded_day"], hours=anchor["hour"])
        key = stamp.isoformat().replace("+00:00", "Z")
        row = observed.get(key)
        mapped.append(dict(cluster_id=anchor["cluster_id"], anchor_utc=key,
            derivation="event UTC calendar date + B+C rounded relative day + anchor UTC hour",
            on_native_epoch=stamp.hour % cadence == 0, temporal_result_present=row is not None and row["result_present"],
            native_boundary_mapping="exact timestamp only; no rounding or interpolation", candidate_window=None))
    return dict(record_type="cross_framework_UTC_alignment", schema_version=1,
        framework_a_d=dict(cadence_hours=cadence, interpolation="forbidden", source="original_gim"),
        framework_b_c=dict(cadence_hours=1, source="hourly_historical_tec", upstream_interpolation="unknown unless separately documented"),
        native_epochs_utc=[r["timestamp_utc"] for r in rows], mapped_anchors=mapped,
        historical_anchor_status="unavailable" if anchors is None else "supplied",
        window_selection="researcher review required; anchors are not complete windows", framework_d_execution="not_performed")
