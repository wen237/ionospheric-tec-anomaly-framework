"""Save supplied scientific results with case identity and reproducible pins.

Serialization only. No scientific executor, detector, network or LLM is called.
Generated bindings are review candidates, not human authorization.
"""

from pathlib import Path

import numpy as np

from src.workflow.scientific_case import canonical, load_case, framework_resolution, utc, framework_threshold
from src.data.gim_cadence import align_native_window
from src.workflow.space_weather_evidence import metadata


def write_json(path, value):
    raw = (canonical(value)+"\n").encode("utf-8")
    with Path(path).open("xb") as stream:
        stream.write(raw)
    return metadata(raw)


def save_case_evidence(case, evidence_root, output_dir, *, temporal=None, historical=None,
                       candidates=None, previews=None, spatial=None, evidence_nature="observed_saved", include_reviewed_epz=False):
    case = load_case(case)
    root = Path(evidence_root).resolve(strict=True)
    target = Path(output_dir).resolve()
    if target.exists() or not target.is_relative_to(root) or target == root:
        raise ValueError("Case evidence requires a fresh child directory beneath its evidence root")
    if evidence_nature not in ("observed_saved", "synthetic"):
        raise ValueError("Declare observed saved results or explicitly synthetic implementation evidence")
    target.mkdir(parents=True, exist_ok=False)
    write_json(target / "case_configuration.json", case.to_dict())
    def save(name, value):
        path = target / name
        return dict(artifact=path.relative_to(root).as_posix(), **write_json(path, value))
    roles = {}
    for role, value, name in (("temporal", temporal, "temporal_evidence.json"),
                               ("historical", historical, "historical_context.json"),
                               ("candidates", candidates, "window_proposal.json"),
                               ("previews", previews, "candidate_previews.json")):
        if value is not None:
            roles[role] = save(name, value)
    if spatial is not None:
        d = case.to_dict()
        resolution = framework_resolution(case, "D")
        experiments = {}
        for label, source in spatial["experiments"].items():
            if label not in ("A", "B"):
                raise ValueError("Comparison labels must be A and B; their UTC windows are case-specific")
            path = target / ("spatial_"+label+".npz")
            with path.open("xb") as stream:
                np.savez_compressed(stream, **source["arrays"])
            experiments[label] = dict(window=source["window"], arrays=dict(artifact=path.relative_to(root).as_posix(), **metadata(path.read_bytes())),
                selection_rationale=source["selection_rationale"], selection_review_status=source["selection_review_status"])
            if d["schema_version"] == 2:
                experiments[label]["native_alignment"] = align_native_window(
                    utc(source["window"]["start_utc"]).replace(tzinfo=None), utc(source["window"]["end_utc"]).replace(tzinfo=None),
                    resolution["cadence_hours"], policy=resolution["alignment_policy"])
        parameters = dict(reference_days=d["rolling_reference"]["days"], k=framework_threshold(case, "D"), grid_orientation="canonical")
        if d["schema_version"] == 2:
            parameters.update(samples_per_day=resolution["samples_per_day"], cadence_hours=resolution["cadence_hours"], temporal_interpolation="none")
        single = set(experiments) == {"A"}
        report = dict(record_type="case_spatial_experiment" if single else "case_spatial_comparison", schema_version=d["schema_version"], case_id=case.case_id,
                      case_configuration_sha256=case.sha256,
                      parameters=parameters,
                      experiments=experiments, input_files=spatial["input_files"],
                      execution_origin="synthetic_fixture" if evidence_nature=="synthetic" else "saved_researcher_results")
        if "verification" in spatial:
            report["verification"] = spatial["verification"]
        roles["spatial"] = save("spatial_experiment.json" if single else "spatial_comparison.json", report)
    if include_reviewed_epz:
        from types import SimpleNamespace
        from src.agent.case_evidence import reviewed_epz_report
        if spatial is None:
            raise ValueError("Reviewed EPZ evidence requires already saved spatial results")
        view=SimpleNamespace(case_config=case,case_bundle=dict(artifacts=roles),
                             arrays={label:source["arrays"] for label,source in spatial["experiments"].items()})
        roles["epz"]=save("epz_diagnostic.json",reviewed_epz_report(view))
    manifest = dict(record_type="scientific_case_evidence_bundle", schema_version=1, case_id=case.case_id,
                    case_configuration_sha256=case.sha256, event=case.event, evidence_nature=evidence_nature, artifacts=roles)
    binding = save("case_manifest.json", manifest)
    write_json(target / "manifest_binding.json", binding)
    # Validate through the same read-only reader before declaring export success.
    from src.agent.scientific_evidence_tools import EvidenceTools
    evidence = EvidenceTools(root, "post_spatial", case_config=case, case_bundle_binding=binding)
    if evidence.bundle is None or any(evidence.status.get("epz_diagnostic" if role=="epz" else role) != "validated_snapshot" for role in roles):
        raise ValueError("Exported case evidence failed validation; partial fresh directory retained for inspection")
    return binding


def save_case_window_investigation(evidence, snapshot, output_dir):
    """Serialize already derived hourly evidence; never derives or runs D."""
    from src.workflow.window_sensitivity import build_window_diagnostic, compare_saved_counts
    from src.agent.scientific_review_agent import validate_output_dir
    if evidence.status.get("spatial") != "validated_snapshot":
        raise ValueError("Validated saved spatial results are required")
    target = validate_output_dir(output_dir, evidence)
    if not target.is_relative_to(evidence.root):
        raise ValueError("Diagnostic must be beneath the host evidence root")
    baseline, extended = (evidence.summaries[label]["window"] for label in ("A", "B"))
    case_id = evidence.bundle["record"]["case_id"]
    event = evidence.bundle["record"]["confirmed_event"]
    diagnostic = build_window_diagnostic(snapshot, baseline, extended, case_id=case_id,
        selected_cells=[dict(latitude=event["latitude"], longitude=event["longitude"])],
        parameters=dict(reference_days=evidence.case_config.to_dict()["rolling_reference"]["days"],
            k=framework_threshold(evidence.case_config, "D"), samples_per_day=framework_resolution(evidence.case_config, "D")["samples_per_day"],
            grid_orientation="canonical"))
    checks = compare_saved_counts(snapshot, baseline, extended, {"baseline": evidence.arrays["A"], "extended": evidence.arrays["B"]})
    if not all(checks.values()):
        raise ValueError("Actual saved hourly evidence differs from spatial counts")
    target.mkdir(parents=True, exist_ok=False)
    path = target / "hourly_snapshot.npz"
    with path.open("xb") as stream:
        np.savez_compressed(stream, **snapshot)
    report = dict(record_type="saved_window_investigation", schema_version=1, case_id=case_id, event=event,
                  diagnostic=diagnostic, hourly_snapshot=dict(artifact=path.name, **metadata(path.read_bytes())),
                  source_evidence=dict(evidence.sources), saved_comparison_checks=checks,
                  original_inputs={s["filename"]: {key:s[key] for key in ("sha256", "size_bytes")} for s in evidence.summaries["B"]["input_files"]})
    pin = write_json(target / "window_diagnostic.json", report)
    binding = dict(artifact=(target / "window_diagnostic.json").relative_to(evidence.root).as_posix(), **pin)
    write_json(target / "binding_candidates.json", dict(window_sensitivity=binding))
    return binding
