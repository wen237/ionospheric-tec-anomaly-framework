"""Immutable, versioned case choices, separate from scientific algorithms."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re

from src.workflow.planning_evidence import _number, _integer, _strict_copy, _text
from src.workflow.window_sensitivity import bounds


CASE_DIRECTORY = Path(__file__).resolve().parents[2] / "config" / "cases"
CASE_IDS = ("afghanistan_2022", "tohoku_2011")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def decode(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("Nonfinite JSON is not supported")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def utc(value):
    if type(value) is not str:
        raise ValueError("UTC timestamps must be explicit strings")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None or stamp.utcoffset() != timedelta(0) or stamp.fold:
        raise ValueError("Explicit unambiguous UTC is required")
    return stamp.astimezone(timezone.utc)


def _point(value):
    if set(value) != {"latitude", "longitude"}:
        raise ValueError("Explicit physical coordinates are required")
    _number(value["latitude"], "latitude", -90, 90)
    _number(value["longitude"], "longitude", -180, 180)


def region_bounds(value):
    if set(value) != {"latitude_min", "latitude_max", "longitude_min", "longitude_max"}:
        raise ValueError("Explicit rectangular region bounds are required")
    for key, number in value.items():
        _number(number, key, -90 if key.startswith("latitude") else -180, 90 if key.startswith("latitude") else 180)
    if value["latitude_min"] > value["latitude_max"] or value["longitude_min"] > value["longitude_max"]:
        raise ValueError("Use ordered region bounds; dateline regions require two explicit boxes")
    return dict(value)


def validate_case(value):
    d = _strict_copy(value)
    fields = "schema_version case_id title review_status event analysis_region tec_inputs temporal rolling_reference anomaly_detection historical candidate_windows space_weather spatial epz".split()
    version = d.get("schema_version") if type(d) is dict else None
    if version == 2:
        fields.append("framework_resolution")
    if type(d) is not dict or set(d) != set(fields) or type(version) is not int or version not in (1, 2):
        raise ValueError("Unsupported scientific case configuration")
    if version == 2:
        r = d["framework_resolution"]
        if type(r) is not dict or set(r) != {"A", "B", "C", "D", "window_alignment_policy"}:
            raise ValueError("Explicit framework temporal resolutions are required")
        if r["window_alignment_policy"] not in ("exact_epochs", "within_requested_interval"):
            raise ValueError("Declare the native UTC boundary mapping policy")
        for framework in ("A", "B", "C", "D"):
            if type(r[framework]) is not dict:
                raise ValueError("Framework resolution must be an object")
            expected = resolution_contract(r[framework].get("cadence_hours"), framework)
            if r[framework] != expected:
                raise ValueError("A/D require native GIM; hourly interpolation is permitted only for B+C")
        if r["A"] != r["D"]:
            raise ValueError("Framework A/D must share the original GIM cadence")
    if type(d["case_id"]) is not str or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", d["case_id"]):
        raise ValueError("Invalid case identity")
    for key in ("title", "review_status"):
        _text(d[key], key)
    event = d["event"]
    if set(event) != set("event_id catalog source_reference time_utc magnitude magnitude_type latitude longitude parameter_status".split()):
        raise ValueError("Invalid case event fields")
    for key in ("event_id", "catalog", "source_reference", "magnitude_type", "parameter_status"):
        _text(event[key], key)
    event["time_utc"]=utc(event["time_utc"]).isoformat().replace("+00:00","Z")
    _number(event["magnitude"], "magnitude", 0, 12)
    _point({key: event[key] for key in ("latitude", "longitude")})
    for key in ("analysis_region", "tec_inputs", "temporal", "historical", "candidate_windows", "space_weather", "spatial", "epz"):
        if type(d[key]) is not dict:
            raise ValueError("Case sections must be objects")
    region = d["analysis_region"]
    if set(region) != {"bounds", "review_status", "description"}:
        raise ValueError("Invalid analysis region")
    if region["bounds"] is not None:
        region_bounds(region["bounds"])
    _text(region["review_status"], "region review status")
    _text(region["description"], "region description")
    inputs = d["tec_inputs"]
    formats = ("modern_hourly_npz", "legacy_hourly_npz") + (("modern_native_npz", "legacy_native_npz") if version == 2 else ())
    if set(inputs) != {"format", "references", "point", "interpolation"} or inputs["format"] not in formats or inputs["interpolation"] != "forbidden":
        raise ValueError("Declare a supported non-interpolating TEC contract")
    _point(inputs["point"])
    for refs in (inputs["references"], d["space_weather"]["references"]):
        if type(refs) is not list or any(type(item) is not dict for item in refs):
            raise ValueError("Input references must be lists of host declarations")
    temporal = d["temporal"]
    if set(temporal) != {"start_utc", "end_utc", "review_status"}:
        raise ValueError("Invalid temporal settings")
    normalized=bounds(temporal)
    temporal.update({key:normalized[key] for key in ("start_utc","end_utc")})
    _text(temporal["review_status"], "temporal review status")
    if set(d["rolling_reference"]) != {"days", "min_samples"}:
        raise ValueError("Invalid rolling reference")
    days = _integer(d["rolling_reference"]["days"], "reference days", 1)
    _integer(d["rolling_reference"]["min_samples"], "minimum reference samples", 1, days)
    if set(d["anomaly_detection"]) != {"k"}:
        raise ValueError("Invalid detector parameters")
    _number(d["anomaly_detection"]["k"], "k", 0)
    h = d["historical"]
    historical_fields = set("reference_period strategy tec_reference catalog_reference catalog_filters observation_days critical_z n_clusters random_state review_status".split())
    optional = {"threshold_multiplier", "n_init"} if version == 2 else set()
    if set(h) - historical_fields - optional or not historical_fields <= set(h):
        raise ValueError("Invalid historical configuration")
    if "n_init" in h:
        _integer(h["n_init"], "n_init", 1)
    if "threshold_multiplier" in h:
        _number(h["threshold_multiplier"], "historical threshold multiplier", 0)
    if h["strategy"] not in (None, "legacy_archive", "pre_event_only", "retrospective_holdout"):
        raise ValueError("Unsupported historical strategy")
    reference = h["tec_reference"]
    if reference is not None:
        if type(reference) is not dict:
            raise ValueError("Historical TEC reference must be an explicit object or null")
        if reference.get("status") == "researcher_confirmed_published_framework_b_source":
            if set(reference) != {"identity", "sha256", "size_bytes", "point", "start_utc", "end_utc", "status", "upstream_interpolation"}:
                raise ValueError("Confirmed B source requires identity, integrity, point and timeline")
            _point(reference["point"])
            if not re.fullmatch(r"[0-9a-f]{64}", reference["sha256"]) or type(reference["size_bytes"]) is not int or reference["size_bytes"] <= 0:
                raise ValueError("Invalid confirmed B source integrity pin")
            period = h["reference_period"]
            if reference["start_utc"] != period["start_date"]+"T00:00:00Z" or reference["end_utc"] != period["end_date"]+"T23:00:00Z":
                raise ValueError("Confirmed B source period differs from historical UTC mapping")
    catalog = h["catalog_reference"]
    if catalog is not None:
        if type(catalog) is not dict:
            raise ValueError("Catalog reference must be an explicit object or null")
        if catalog.get("format") == "legacy_eqlist_npy":
            from src.workflow.earthquake_catalog_adapter import LEGACY_EQLIST_COLUMNS
            if (catalog.get("columns") != list(LEGACY_EQLIST_COLUMNS) or catalog.get("time_convention") != "UTC"
                    or type(catalog.get("sha256")) is not str or not re.fullmatch(r"[0-9a-f]{64}",catalog["sha256"])
                    or type(catalog.get("size_bytes")) is not int or catalog["size_bytes"] <= 0
                    or not catalog.get("identity")):
                raise ValueError("Declare the exact original catalog, integrity pin, UTC and column definitions")
    if h["strategy"] == "legacy_archive" and date.fromisoformat(h["reference_period"]["end_date"]) >= utc(event["time_utc"]).date():
        raise ValueError("Legacy archive would include the target event; select a leakage-safe strategy")
    if set(h["reference_period"]) != {"start_date", "end_date"} or date.fromisoformat(h["reference_period"]["start_date"]) > date.fromisoformat(h["reference_period"]["end_date"]):
        raise ValueError("Invalid historical reference period")
    for key, minimum in (("observation_days", 1), ("n_clusters", 2), ("random_state", 0)):
        _integer(h[key], key, minimum)
    _number(h["critical_z"], "critical z", 0)
    if set(h["catalog_filters"]) != {"minimum_magnitude", "daily_representative", "region"} or h["catalog_filters"]["daily_representative"] != "maximum_magnitude_per_utc_day":
        raise ValueError("Declare externally filtered daily-representative catalog semantics")
    _number(h["catalog_filters"]["minimum_magnitude"], "minimum magnitude", 0)
    candidates = d["candidate_windows"]
    required = {"policy", "selected_cluster_ids", "review_status", "published_reference"}
    optional = {"published_findings"} if version == 2 else set()
    if not required <= set(candidates) or set(candidates) - required - optional or candidates["policy"] != "anchor_based_daily_expansion_v1":
        raise ValueError("Unsupported candidate-window policy")
    if "published_findings" in candidates:
        findings = candidates["published_findings"]
        if (type(findings) is not dict or set(findings) != {"source_reference", "conclusions"}
                or not isinstance(findings["source_reference"], str) or not findings["source_reference"]
                or type(findings["conclusions"]) is not list or not findings["conclusions"]
                or any(type(s) is not str or not s for s in findings["conclusions"])):
            raise ValueError("Published findings require a source and explicit conclusions")
    ids = candidates["selected_cluster_ids"]
    if type(ids) is not list or len(set(ids)) != len(ids) or any(type(i) is not int or not 0 <= i < h["n_clusters"] for i in ids):
        raise ValueError("Select explicit distinct cluster IDs")
    if candidates["published_reference"] is not None:
        reference=bounds(candidates["published_reference"])
        candidates["published_reference"].update({key:reference[key] for key in ("start_utc","end_utc")})
    if d["space_weather"]["indices"] != ["kp", "dst", "f107"]:
        raise ValueError("Kp, Dst and F10.7 evidence are required adapter interfaces")
    s = d["spatial"]
    spatial_fields = {"grid_orientation", "grid_shape", "ratio_denominator", "windows", "execution"}
    if (not spatial_fields <= set(s) or set(s) - spatial_fields != ({"threshold_multiplier"} if "threshold_multiplier" in s and version == 2 else set())
            or s["grid_orientation"] != "canonical" or s["grid_shape"] != [71, 73]
            or s["ratio_denominator"] != ("full_target_observations" if version == 2 else "full_target_hours") or s["execution"] != "researcher_controlled" or type(s["windows"]) is not list):
        raise ValueError("Preserve canonical grids, full target hours and researcher-controlled execution")
    if "threshold_multiplier" in s:
        _number(s["threshold_multiplier"], "spatial threshold multiplier", 0)
    for window in s["windows"]:
        selected=bounds(window)
        window.update({key:selected[key] for key in ("start_utc","end_utc")})
        if selected["start_utc"] < temporal["start_utc"] or selected["end_utc"] > temporal["end_utc"]:
            raise ValueError("Spatial testing windows must lie within the declared temporal coverage")
    epz = d["epz"]
    if set(epz) != {"methodology", "review_status", "radius_km", "method_reference", "limitations"}:
        raise ValueError("Invalid EPZ methodology declaration")
    if epz["review_status"] not in ("unreviewed", "researcher_reviewed", "legacy_researcher_reviewed"):
        raise ValueError("Invalid EPZ review state")
    if epz["radius_km"] is not None:
        _number(epz["radius_km"], "EPZ radius", 0)
    if epz["review_status"] != "unreviewed" and (epz["methodology"] is None or epz["radius_km"] is None or not epz["method_reference"]):
        raise ValueError("Reviewed EPZ requires a documented methodology and radius")
    if type(epz["limitations"]) is not list or not epz["limitations"] or any(type(item) is not str or not item.strip() for item in epz["limitations"]):
        raise ValueError("EPZ limitations must remain explicit")
    if d["case_id"] == "tohoku_2011" and epz["methodology"] == "legacy_grid_center_reference":
        raise ValueError("Tohoku cannot inherit the Afghanistan EPZ method or mask")
    return d


@dataclass(frozen=True)
class ScientificCase:
    serialized: str

    def __post_init__(self):
        object.__setattr__(self, "serialized", canonical(validate_case(decode(self.serialized))))

    @classmethod
    def from_dict(cls, value):
        return cls(canonical(_strict_copy(value)))

    def to_dict(self):
        return decode(self.serialized)

    @property
    def case_id(self):
        return self.to_dict()["case_id"]

    @property
    def sha256(self):
        return hashlib.sha256(self.serialized.encode("utf-8")).hexdigest()

    @property
    def event(self):
        return self.to_dict()["event"]

    @property
    def required_tec_window(self):
        d = self.to_dict()
        start = utc(d["temporal"]["start_utc"]) - timedelta(days=d["rolling_reference"]["days"])
        return dict(start_utc=start.strftime("%Y-%m-%dT%H:00:00Z"), end_utc=d["temporal"]["end_utc"])


def load_case(identity_or_path):
    if isinstance(identity_or_path, ScientificCase):
        return identity_or_path
    path = CASE_DIRECTORY / (identity_or_path + ".json") if identity_or_path in CASE_IDS else Path(identity_or_path)
    return ScientificCase.from_dict(decode(path.read_bytes()))


def resolution_contract(cadence_hours, framework):
    if type(cadence_hours) is not int or cadence_hours not in (1, 2) or framework not in ("A", "B", "C", "D"):
        raise ValueError("Invalid framework cadence")
    if framework in ("B", "C") and cadence_hours != 1:
        raise ValueError("Historical B+C analysis requires hourly TEC")
    return dict(cadence_hours=cadence_hours, samples_per_day=24 // cadence_hours,
                source="original_gim" if framework in ("A", "D") else "historical_tec",
                interpolation="forbidden" if framework in ("A", "D") else "permitted_only_in_bc")


def framework_resolution(case, framework):
    d = load_case(case).to_dict()
    r = d.get("framework_resolution")
    return dict(resolution_contract(1, framework) if r is None else r[framework],
                alignment_policy="exact_epochs" if r is None else r["window_alignment_policy"])


def framework_threshold(case, framework):
    """Separate A's confirmed k from optional B+C/D overrides; V1 is unchanged."""
    if framework not in ("A", "B", "C", "D"):
        raise ValueError("Unknown framework")
    d = load_case(case).to_dict()
    section = d["historical"] if framework in ("B", "C") else d["spatial"] if framework == "D" else {}
    return section.get("threshold_multiplier", d["anomaly_detection"]["k"])
