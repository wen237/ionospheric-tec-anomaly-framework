"""Verify saved native spatial evidence. No anomaly detector or model is called."""
from datetime import timedelta
from pathlib import Path

import numpy as np

from src.workflow.scientific_case import ScientificCase, utc, framework_threshold, canonical
from src.workflow.space_weather_evidence import metadata
from src.data.gim_cadence import align_native_window
from src.workflow.native_gim_input_adapter import load_spatial_tec_from_native_gim
from src.workflow.spatial_summary_export import _maximum_anomaly
from examples.diagnose_afghanistan_epicentral_zone import great_circle_distances_km, center_membership


def pin(path):
    return metadata(Path(path).read_bytes())


def read(path):
    from src.agent.scientific_evidence_tools import strict_json
    return strict_json(Path(path).read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_saved_spatial_run(run_dir, plan_path, expected_plan_sha256, *, previous_code_pins=None):
    run, plan_path = Path(run_dir).resolve(), Path(plan_path).resolve()
    require(pin(plan_path)["sha256"] == expected_plan_sha256, "Reviewed plan hash mismatch")
    plan, outcome, attempt = read(plan_path), read(run/"outcome.json"), read(run/"attempt.json")
    case = ScientificCase.from_dict(plan["case_configuration"])
    require(case.sha256 == plan["case_configuration_sha256"], "Case configuration mismatch")
    require(run == Path(plan["output_directory"]).resolve(), "Saved run is outside the approved destination")
    require(attempt == dict(status="started", plan_sha256=expected_plan_sha256), "Attempt lineage mismatch")
    require(outcome["plan_sha256"] == expected_plan_sha256 and outcome["framework_d_executed"] is True
        and outcome["status"] == "completed_pending_offline_verification", "Incomplete saved execution")
    require(not (run/"failure.json").exists(), "Failure record is present")
    required_files = {"attempt.json", "spatial_arrays.npz", "spatial_summary.json", "positive_spatial.png", "negative_spatial.png"}
    require(set(outcome["artifacts"]) == required_files, "Incomplete output inventory")
    for name, expected in outcome["artifacts"].items():
        require(pin(run/name) == expected, "Output hash mismatch: "+name)
    require(outcome["sources"] == plan["original_inputs"], "Input lineage mismatch")
    for row in plan["original_inputs"]:
        require(pin(row["path"]) == {k:row[k] for k in ("sha256", "size_bytes")}, "Original input hash mismatch")
    for path, expected in plan["saved_evidence_sources"].items():
        require(pin(path) == expected, "Original saved evidence hash mismatch")
    changed_readers = []
    for path, expected in plan["code"].items():
        if pin(path) != expected:
            relative = Path(path).resolve().relative_to(Path.cwd()).as_posix()
            require(previous_code_pins is not None and previous_code_pins.get(relative) == expected,
                    "Unexplained execution code drift: "+path)
            changed_readers.append(relative)
    p, window = plan["parameters"], plan["window"]
    start, end = (utc(window[k]).replace(tzinfo=None) for k in ("start_utc", "end_utc"))
    cadence = 24 // p["samples_per_day"]
    alignment = align_native_window(start,end,cadence,policy="within_requested_interval")
    n = alignment["observation_count"]
    require(p["target_native_observations"] == p["ratio_denominator"] == n
            and p["k"] == framework_threshold(case,"D")
            and p["reference_days"] == case.to_dict()["rolling_reference"]["days"]
            and p["grid_orientation"] == "canonical" and p["temporal_interpolation"] == "none", "Scientific parameters mismatch")
    source = load_spatial_tec_from_native_gim([row["path"] for row in plan["original_inputs"]],start,end,
        reference_days=p["reference_days"],alignment_policy="within_requested_interval")
    require(source.window_steps == n and source.samples_per_day == p["samples_per_day"]
            and source.temporal_provenance == plan["native_provenance"], "Native source coverage/provenance mismatch")
    with np.load(run/"spatial_arrays.npz",allow_pickle=False) as z:
        a = {key:z[key].copy() for key in z.files}
    required = {"positive_counts","negative_counts","positive_ratio","negative_ratio","latitudes","longitudes", "ratio_denominator",
        "target_input_finite_counts","initial_reference_input_finite_counts","distance_from_epicenter_km","legacy_epz_membership","target_utc"}
    require(set(a) == required, "Unexpected saved array fields")
    lat, lon = a["latitudes"], a["longitudes"]
    require(np.array_equal(lat,np.linspace(-87.5,87.5,71)) and np.array_equal(lon,np.linspace(-180,180,73)), "Canonical grid mismatch")
    require(a["ratio_denominator"].shape == () and a["ratio_denominator"].dtype.kind in "iu" and int(a["ratio_denominator"]) == n, "Denominator mismatch")
    epochs = np.array([t.isoformat()+"Z" for t in source.timestamps[-n:]])
    require(np.array_equal(a["target_utc"],epochs) and len(np.unique(epochs)) == n, "Native timestamps mismatch")
    for pol in ("positive","negative"):
        counts, ratios = a[pol+"_counts"], a[pol+"_ratio"]
        require(counts.shape == ratios.shape == (71,73) and np.isfinite(counts).all() and np.isfinite(ratios).all()
                and np.equal(counts,np.floor(counts)).all() and np.all((counts>=0)&(counts<=n)), "Invalid spatial counts/ratios")
        require(np.array_equal(ratios,counts/n*100.0), "Count/percentage mismatch")
    ref = p["reference_days"]*p["samples_per_day"]
    for key, expected in (("target_input_finite_counts",np.isfinite(source.tec[-n:]).sum(axis=0).reshape(71,73)),
        ("initial_reference_input_finite_counts",np.isfinite(source.tec[:ref]).sum(axis=0).reshape(71,73))):
        require(a[key].dtype.kind in "iu" and np.array_equal(a[key],expected), "Finite-input diagnostic mismatch: "+key)
    require(np.all(a["positive_counts"]+a["negative_counts"] <= a["target_input_finite_counts"]), "Anomalies exceed finite target inputs")
    event = case.event
    glat,glon = np.meshgrid(lat,lon,indexing="ij")
    distances = great_circle_distances_km(event["latitude"],event["longitude"],glat,glon)
    radius = 10.0 ** (0.43 * event["magnitude"])
    require(plan["epz"]["radius_km"] == radius and plan["epz"]["physical_boundary_validated"] is False
            and plan["epz"]["association_verified_by_membership"] is False, "Legacy EPZ declaration mismatch")
    require(a["legacy_epz_membership"].dtype.kind == "b" and np.array_equal(a["distance_from_epicenter_km"],distances)
        and np.array_equal(a["legacy_epz_membership"],center_membership(distances,radius)), "EPZ distance/membership mismatch")
    s = read(run/"spatial_summary.json")
    require(s["case_id"] == case.case_id and s["window"] == window and s["parameters"] == p
        and s["native_provenance"] == source.temporal_provenance and s["epicenter"] == event, "Summary provenance mismatch")
    peaks = {pol:_maximum_anomaly(a[pol+"_ratio"],lat,lon,grid_orientation="canonical") for pol in ("positive","negative")}
    require(s["peaks"] == peaks, "Global peak values/coordinates/ties mismatch")
    i,j = int(np.argmin(abs(lat-event["latitude"]))),int(np.argmin(abs((lon-event["longitude"]+180)%360-180)))
    nearest = dict(latitude=float(lat[i]),longitude=float(lon[j]),distance_km=float(distances[i,j]),
        **{key:float(a[key][i,j]) for key in ("positive_counts","negative_counts","positive_ratio","negative_ratio")})
    require(s["nearest_epicentral_grid"] == nearest, "Nearest epicentral-grid summary mismatch")
    require(s["legacy_epz"] == dict(**plan["epz"],included_grid_centers=int(a["legacy_epz_membership"].sum()),physical_areal_coverage_computed=False), "EPZ summary mismatch")
    require(s["spatial_association_verified_by_epz"] is False and s["researcher_review"] == "pending", "Unsupported scientific approval")
    from PIL import Image
    plots = {}
    for name in ("positive_spatial.png","negative_spatial.png"):
        with Image.open(run/name) as im:
            require(im.format == "PNG", "Invalid plot format")
            plots[name] = dict(size=list(im.size),sha256=pin(run/name)["sha256"])
            im.verify()
    japan = (glat>=35)&(glat<=45)&(glon>=135)&(glon<=150)
    def distribution(mask):
        return dict(grid_positions=int(mask.sum()),positive_maximum_percent=float(a["positive_ratio"][mask].max()),
            negative_maximum_percent=float(a["negative_ratio"][mask].max()),
            positive_unweighted_mean_percent=float(a["positive_ratio"][mask].mean()),
            negative_unweighted_mean_percent=float(a["negative_ratio"][mask].mean()))
    quality = dict(target_missing_grid_observations=int(n*71*73-a["target_input_finite_counts"].sum()),
        initial_reference_missing_grid_observations=int(ref*71*73-a["initial_reference_input_finite_counts"].sum()),
        target_grid_positions_with_missing_inputs=int(np.count_nonzero(a["target_input_finite_counts"]<n)),
        effective_detector_valid_counts=None, interpretation="Finite inputs are availability only; zero anomalies do not prove valid normal observations")
    result = dict(record_type="offline_saved_spatial_verification",passed=True,case_id=case.case_id,
        original_run_artifacts={f.name:pin(f) for f in run.iterdir() if f.is_file()},plan_sha256=expected_plan_sha256,
        native_alignment=alignment,reference_native_observations=ref,parameters=p,peaks=peaks,nearest_epicentral_grid=nearest,
        epz_radius_km=radius,epz_included_grid_positions=int(a["legacy_epz_membership"].sum()),quality=quality,plots=plots,
        descriptive_regions=dict(northeastern_japan_context=distribution(japan),outside_japan_context=distribution(~japan),
            southern_high_latitudes=distribution(glat<=-60)),region_definitions="Japan context 35-45 N,135-150 E; descriptive only, not a selected scientific region/criterion",
        post_execution_code_changes=changed_readers,framework_recomputed=False,scientific_approval=False,
        detector_verification_scope="Hash-pinned original detector and parameters; saved arithmetic, coordinates, source availability and geometry checked without rerunning anomaly detection")
    for row in plan["original_inputs"]:
        require(pin(row["path"]) == {k:row[k] for k in ("sha256","size_bytes")}, "Original input changed during verification")
    require(all(pin(run/name)==expected for name,expected in outcome["artifacts"].items()), "Saved run changed during verification")
    return result, a
