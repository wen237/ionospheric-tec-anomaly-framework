"""Prepare pinned native-GIM experiments; execution requires a separate CLI action.

Preparation loads/validates observations only. It never invokes a detector.
"""
import argparse
from datetime import timedelta
from pathlib import Path
import sys

import numpy as np

from src.workflow.scientific_case import load_case, utc, framework_resolution, framework_threshold
from src.workflow.space_weather_evidence import metadata
from src.workflow.case_evidence_export import write_json
from src.workflow.case_input_preflight import preflight_tec_inputs
from src.workflow.native_gim_input_adapter import load_spatial_tec_from_native_gim
from src.agent.scientific_evidence_tools import strict_json


LIMITATIONS = [
    "Magnitude-radius extrapolation to Mw9.1 is not physically validated and may be poorly discriminative.",
    "Membership of a very large legacy EPZ does not verify earthquake association or a physical boundary.",
    "Grid-center great-circle membership differs from historical visual grid-cell/circle overlap.",
    "Legacy plots use radius/111 degrees; projection clipping is not a change to the scientific radius.",
    "Retain valid measured spatial evidence independently of EPZ applicability; physical attribution remains unresolved.",
]


def read(path):
    return strict_json(Path(path).read_bytes())


def pin(path):
    return metadata(Path(path).read_bytes())


def epz_reference(magnitude):
    return dict(relation="R_km = 10 ** (0.43 * M)", magnitude=magnitude,
        radius_km=10.0 ** (0.43 * magnitude), method_reference="10.1007/BF00876083",
        distance_method="wrapped spherical haversine; Earth radius 6371.0088 km",
        membership_rule="grid_center_distance_km <= radius_km", evidence_role="legacy_literature_reference",
        physical_boundary_validated=False, association_verified_by_membership=False,
        limitations=LIMITATIONS)


def validate_selection(case, selection, previews):
    from src.workflow.window_sensitivity import bounds
    d = case.to_dict()
    window = bounds(selection["window"])
    if (selection["case_id"] != case.case_id or selection["evidence_role"] != "researcher_approved_selection"
            or selection["approved_by"] != "human_researcher" or selection["target_polarity"] != "positive"
            or selection["candidate_policy"] != d["candidate_windows"]["policy"]
            or selection["real_execution_actor"] != "researcher_only"
            or selection["exploratory_windows_approved"] is not False):
        raise ValueError("Explicit researcher positive-window selection is required")
    matches = [a for a in previews["anchor_reports"] if a["anchor"]["cluster_id"] == selection["cluster_id"]]
    if (len(matches) != 1 or matches[0]["anchor"]["dominant_polarity"] != 1
            or matches[0]["anchor"]["rounded_day"] != selection["anchor_day"]
            or matches[0]["candidate_window"] is None
            or bounds(matches[0]["candidate_window"]) != window
            or bounds(d["candidate_windows"]["published_reference"]) != window):
        raise ValueError("Selection does not match the positive deterministic/published window")
    return window


def input_preflight(case, window, original):
    """Use a derived coverage view without editing the accepted case config."""
    from src.workflow.scientific_case import ScientificCase
    d = case.to_dict()
    d["temporal"].update(start_utc=window["start_utc"], end_utc=window["end_utc"])
    coverage = ScientificCase.from_dict(d)
    first = utc(window["start_utc"]).date() - timedelta(days=d["rolling_reference"]["days"])
    last = utc(window["end_utc"]).date()
    paths = [Path(row["path"]) for row in original["files"]
             if first.strftime("%Y%j") <= Path(row["path"]).stem.removeprefix("gim") <= last.strftime("%Y%j")]
    expected = {Path(row["path"]).name: {k:row[k] for k in ("sha256", "size_bytes")}
                for row in original["files"]}
    report = preflight_tec_inputs(coverage, paths, expected_pins=expected)
    if not report["ready_for_native_adapter"]:
        raise ValueError("Incomplete original GIM reference/target inputs")
    spatial = load_spatial_tec_from_native_gim(paths, utc(window["start_utc"]).replace(tzinfo=None),
        utc(window["end_utc"]).replace(tzinfo=None), reference_days=d["rolling_reference"]["days"],
        alignment_policy=framework_resolution(case, "D")["alignment_policy"])
    if spatial.samples_per_day != framework_resolution(case, "D")["samples_per_day"]:
        raise ValueError("Native cadence mismatch")
    for path in paths:
        if pin(path) != expected[path.name]:
            raise ValueError("Original input changed during preparation")
    report.update(actual_native_observations=spatial.window_steps,
        reference_native_observations=spatial.reference_days * spatial.samples_per_day,
        first_epoch_utc=spatial.timestamps[0].isoformat()+"Z", last_epoch_utc=spatial.timestamps[-1].isoformat()+"Z",
        framework_d_executed=False, temporal_interpolation="none")
    return report, paths, spatial


def prepare(case, selection_path, original_path, evidence_root, output):
    case = load_case(case)
    selection_path, original_path, evidence_root, output = map(Path, (selection_path, original_path, evidence_root, output))
    selection = read(selection_path)
    binding = read(evidence_root / "pre_spatial_v2/manifest_binding.json")
    manifest_path = evidence_root / binding["artifact"]
    if pin(manifest_path) != {k:binding[k] for k in ("sha256", "size_bytes")}:
        raise ValueError("Pre-Spatial manifest pin mismatch")
    manifest = read(manifest_path)
    if manifest["case_id"] != case.case_id or manifest["case_configuration_sha256"] != case.sha256:
        raise ValueError("Accepted pre-spatial evidence differs from configured case")
    snapshots = {manifest_path.resolve().as_posix(): pin(manifest_path),
        selection_path.resolve().as_posix(): pin(selection_path), original_path.resolve().as_posix(): pin(original_path)}
    for source in manifest["artifacts"].values():
        path = evidence_root / source["artifact"]
        if pin(path) != {k:source[k] for k in ("sha256", "size_bytes")}:
            raise ValueError("Saved evidence source pin mismatch")
        snapshots[path.resolve().as_posix()] = pin(path)
    window = validate_selection(case, selection, read(evidence_root / manifest["artifacts"]["previews"]["artifact"]))
    report, paths, spatial = input_preflight(case, window, read(original_path))
    if spatial.window_steps != selection["expected_native_observations"]:
        raise ValueError("Selection observation count mismatch")
    code = {p.as_posix(): pin(p) for directory in (Path("src"),) for p in directory.rglob("*.py")}
    code[Path(__file__).resolve().as_posix()] = pin(__file__)
    plan = dict(record_type="researcher_controlled_native_spatial_experiment", schema_version=1,
        case_configuration=case.to_dict(), case_configuration_sha256=case.sha256,
        selection=selection, window=window, parameters=dict(k=framework_threshold(case, "D"),
        reference_days=spatial.reference_days, samples_per_day=spatial.samples_per_day,
        target_native_observations=spatial.window_steps, ratio_denominator=spatial.window_steps,
        grid_orientation="canonical", temporal_interpolation="none"),
        original_inputs=[dict(path=str(p.resolve()), **pin(p)) for p in paths],
        saved_evidence_sources=snapshots, code=code, native_provenance=spatial.temporal_provenance,
        epz=epz_reference(case.event["magnitude"]), output_directory=str((output / "spatial_run_01").resolve()),
        execution_actor="researcher_only", framework_d_executed=False, llm_authorized=False)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "input_preflight.json", report)
    write_json(output / "execution_plan.json", plan)
    return plan


def execute(plan_path, expected_sha256, *, researcher_execute=False):
    """Only the explicitly invoked researcher CLI reaches the existing detector."""
    if not researcher_execute:
        raise ValueError("Researcher execution flag is required")
    if pin(plan_path)["sha256"] != expected_sha256:
        raise ValueError("Reviewed execution plan SHA-256 mismatch")
    plan = read(plan_path)
    from src.workflow.scientific_case import ScientificCase
    case = ScientificCase.from_dict(plan["case_configuration"])
    if case.sha256 != plan["case_configuration_sha256"]:
        raise ValueError("Case hash mismatch")
    for source, expected in {**plan["code"], **plan["saved_evidence_sources"]}.items():
        if pin(source) != expected:
            raise ValueError("Reviewed code/evidence changed: " + source)
    paths = []
    for row in plan["original_inputs"]:
        path = Path(row["path"])
        if pin(path) != {k:row[k] for k in ("sha256", "size_bytes")}:
            raise ValueError("Original GIM pin mismatch")
        paths.append(path)
    dest = Path(plan["output_directory"])
    dest.mkdir(parents=True, exist_ok=False)  # Irrevocable attempt marker; no retry/overwrite.
    write_json(dest / "attempt.json", dict(status="started", plan_sha256=expected_sha256))
    try:
        spatial = load_spatial_tec_from_native_gim(paths, utc(plan["window"]["start_utc"]).replace(tzinfo=None),
            utc(plan["window"]["end_utc"]).replace(tzinfo=None), reference_days=plan["parameters"]["reference_days"],
            alignment_policy="within_requested_interval")
        if spatial.window_steps != plan["parameters"]["target_native_observations"]:
            raise ValueError("Native observation mismatch")
        from src.spatial_verification.spatial_anomaly import compute_spatial_anomalies
        from src.workflow.spatial_summary_export import _maximum_anomaly
        from src.spatial_verification.spatial_plot import save_spatial_anomaly_plot
        from examples.diagnose_afghanistan_epicentral_zone import great_circle_distances_km, center_membership
        lat, lon = np.linspace(-87.5, 87.5, 71), np.linspace(-180, 180, 73)
        result = compute_spatial_anomalies(spatial.tec, spatial.samples_per_day, spatial.reference_days,
            spatial.window_steps, plan["parameters"]["k"], lat, lon)
        glat, glon = np.meshgrid(lat, lon, indexing="ij")
        event = case.event
        distances = great_circle_distances_km(event["latitude"], event["longitude"], glat, glon)
        mask = center_membership(distances, plan["epz"]["radius_km"])
        arrays = {key:getattr(result, key) for key in ("positive_counts", "negative_counts", "positive_ratio", "negative_ratio")}
        arrays.update(latitudes=lat, longitudes=lon, ratio_denominator=np.array(result.window_steps),
            target_input_finite_counts=np.isfinite(spatial.tec[-spatial.window_steps:]).sum(axis=0).reshape(71,73),
            initial_reference_input_finite_counts=np.isfinite(spatial.tec[:spatial.reference_days*spatial.samples_per_day]).sum(axis=0).reshape(71,73),
            distance_from_epicenter_km=distances, legacy_epz_membership=mask,
            target_utc=np.array([t.isoformat()+"Z" for t in spatial.timestamps[-spatial.window_steps:]]))
        with (dest / "spatial_arrays.npz").open("xb") as stream:
            np.savez_compressed(stream, **arrays)
        i = int(np.argmin(abs(lat-event["latitude"]))); j = int(np.argmin(abs(lon-event["longitude"])))
        summary = dict(record_type="saved_native_spatial_experiment", case_id=case.case_id,
            parameters=plan["parameters"], window=plan["window"], native_provenance=spatial.temporal_provenance,
            epicenter=event, peaks={pol:_maximum_anomaly(arrays[pol+"_ratio"],lat,lon,grid_orientation="canonical") for pol in ("positive","negative")},
            nearest_epicentral_grid=dict(latitude=float(lat[i]),longitude=float(lon[j]),distance_km=float(distances[i,j]),
                **{key:float(value[i,j]) for key,value in arrays.items() if key in ("positive_counts","negative_counts","positive_ratio","negative_ratio")}),
            legacy_epz=dict(**plan["epz"], included_grid_centers=int(mask.sum()), physical_areal_coverage_computed=False),
            availability_limitation="Finite inputs do not imply effective valid detector decisions; full target denominator is preserved.",
            physical_attribution="unresolved", spatial_association_verified_by_epz=False, researcher_review="pending")
        write_json(dest / "spatial_summary.json", summary)
        for pol in ("positive", "negative"):
            save_spatial_anomaly_plot(result, polarity=pol, output_path=dest/(pol+"_spatial.png"),
                start_time=utc(plan["window"]["start_utc"]), end_time=utc(plan["window"]["end_utc"]),
                epicenter_latitude=event["latitude"],epicenter_longitude=event["longitude"],magnitude=event["magnitude"],
                grid_orientation="canonical",cadence_hours=24//spatial.samples_per_day,show_boundaries=False)
        for row in plan["original_inputs"]:
            if pin(row["path"]) != {k:row[k] for k in ("sha256", "size_bytes")}:
                raise ValueError("Original source changed during execution")
        write_json(dest / "outcome.json", dict(status="completed_pending_offline_verification",
            framework_d_executed=True, plan_sha256=expected_sha256,
            sources=plan["original_inputs"],artifacts={p.name:pin(p) for p in dest.iterdir() if p.is_file()},
            post_spatial_live_authorized=False))
    except Exception as exc:
        write_json(dest / "failure.json", dict(status="failed_attempt_preserved",error_type=type(exc).__name__,message=str(exc)))
        raise
    return dest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    p = subs.add_parser("prepare")
    for name in ("case", "selection", "original-provenance", "evidence-root", "output-dir"):
        p.add_argument("--"+name,required=True)
    p = subs.add_parser("run")
    p.add_argument("--plan", type=Path,required=True)
    p.add_argument("--sha256",required=True)
    p.add_argument("--researcher-execute",action="store_true")
    args = parser.parse_args(argv)
    if args.action == "prepare":
        prepare(args.case,args.selection,args.original_provenance,args.evidence_root,args.output_dir)
    else:
        print(execute(args.plan,args.sha256,researcher_execute=args.researcher_execute))
    return 0


if __name__ == "__main__":
    sys.exit(main())
