"""Case-bound saved evidence adapter for the existing read-only Agent tools.

The original Afghanistan bundle reader remains available. This versioned adapter
uses host-pinned artifact identities, never case-name-derived filesystem paths.
No detector, Framework D runner, network or LLM is called here.
"""

from types import SimpleNamespace
from zipfile import BadZipFile

import numpy as np

from src.workflow.scientific_case import canonical, load_case, region_bounds, framework_resolution, utc, framework_threshold
from src.data.gim_cadence import align_native_window
from src.workflow.window_sensitivity import bounds
from src.workflow.window_planning import _temporal, _historical, plan_anchor_based_daily_windows, preview_anchor_based_daily_windows
from src.agent.epz_evidence import host_binding


ROLES = {"temporal", "historical", "candidates", "previews", "spatial", "epz"}
REQUIRED = dict(get_temporal_summary="temporal", inspect_anomaly_interval="temporal",
                inspect_temporal_window_page="temporal",
                get_historical_context="historical", list_candidate_windows="candidates",
                get_spatial_experiment_summary="spatial", compare_spatial_experiments="spatial",
                inspect_spatial_grid_cell="spatial", inspect_spatial_distance="spatial", get_spatial_region_summary="spatial")


def validate_binding(pin, maximum_bytes):
    if type(pin) is not dict or set(pin) != {"artifact", "sha256", "size_bytes"}:
        raise ValueError("A case bundle requires an independent host artifact/SHA-256/size binding")
    result = host_binding("post_spatial", pin["artifact"], pin["sha256"], pin["size_bytes"], maximum_bytes)
    if result is None:
        raise ValueError("Case bundle pin must be complete")
    return result


def _event(case):
    return dict(case_id=case.case_id, **{key: case.event[key] for key in ("event_id", "time_utc", "source_reference")})


def scientific_roles(evidence):
    """Host-derived roles: neither model prose nor a preview can grant approval."""
    case = evidence.case_config.to_dict()
    policy = case["candidate_windows"]
    return dict(
        published_reference=dict(evidence_role="published_reference", window=policy["published_reference"],
            findings=policy.get("published_findings"), current_project_spatial_validation=False),
        rule_based_candidate=dict(evidence_role="rule_based_candidate", policy=policy["policy"],
            preview_status=evidence.status.get("previews", "not_supplied"), researcher_approval=False),
        agent_exploratory_proposal=dict(evidence_role="agent_exploratory_proposal",
            authority="New proposals require evidence, rationale and researcher review; cannot replace references or candidates"),
        researcher_approved_selection=dict(evidence_role="researcher_approved_selection",
            selected_cluster_ids=policy["selected_cluster_ids"], windows=case["spatial"]["windows"],
            execution_authorized_by_this_record=False))


def annotate_assessment(checked, evidence):
    """Attach host-derived provenance roles after strict submission validation."""
    roles = scientific_roles(evidence)
    checked["scientific_evidence_roles"] = roles
    for proposal in checked.get("follow_up_experiments", []):
        proposal["evidence_role"] = "agent_exploratory_proposal"
        proposal["window_relationships"] = []
        for w in proposal["proposed_windows"]:
            normalized = bounds(w)
            matches = [dict(anchor=r["anchor"], historical_content_sha256=evidence.previews["evidence_references"]["historical"]["content_sha256"])
                for r in evidence.previews["anchor_reports"]
                if r["candidate_window"] is not None and bounds(r["candidate_window"]) == normalized]
            published = roles["published_reference"]["window"]
            proposal["window_relationships"].append(dict(window=normalized,
                matches_published_reference=published is not None and bounds(published) == normalized,
                matches_rule_based_candidates=matches,
                researcher_approved=any(bounds(s) == normalized for s in roles["researcher_approved_selection"]["windows"]),
                execution_authorized=False))


def _artifact(evidence, pin):
    from src.agent.scientific_evidence_tools import MAX_FILE_BYTES
    pin = validate_binding(pin, MAX_FILE_BYTES)
    return evidence._json(pin["artifact"], pin)


def initialize(evidence, pin):
    """Validate independent evidence types; one missing type cannot supply another."""
    from src.agent.scientific_evidence_tools import MAX_FILE_BYTES
    evidence.case_binding = validate_binding(pin, MAX_FILE_BYTES)
    evidence.case_bundle = None
    evidence.bundle = None
    evidence.status.update(temporal="unavailable_or_invalid", historical="unavailable_or_invalid", candidates="unavailable_or_invalid")
    if evidence.mode == "post_spatial":
        evidence.status["spatial"] = "unavailable_or_invalid"
    try:
        manifest = _artifact(evidence, evidence.case_binding)
        if (set(manifest) != {"record_type", "schema_version", "case_id", "case_configuration_sha256", "event", "evidence_nature", "artifacts"}
                or manifest["record_type"] != "scientific_case_evidence_bundle" or type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1
                or manifest["case_id"] != evidence.case_config.case_id or manifest["case_configuration_sha256"] != evidence.case_config.sha256
                or manifest["event"] != evidence.case_config.event or manifest["evidence_nature"] not in ("observed_saved", "synthetic")
                or type(manifest["artifacts"]) is not dict or not set(manifest["artifacts"]) <= ROLES):
            raise ValueError("Case bundle identity/configuration mismatch")
        for role, declaration in manifest["artifacts"].items():
            validate_binding(declaration, MAX_FILE_BYTES)  # No Pre-Spatial file lookup.
        if len({p["artifact"] for p in manifest["artifacts"].values()}) != len(manifest["artifacts"]):
            raise ValueError("Case artifact roles require distinct identities")
        evidence.case_bundle = manifest
        evidence.bundle = dict(record=dict(case_id=manifest["case_id"], confirmed_event=manifest["event"]),
                               analysis_coverage=bounds(evidence.case_config.to_dict()["temporal"]))
    except (OSError, ValueError, KeyError, TypeError):
        return
    case = evidence.case_config.to_dict()
    for role in ("temporal", "historical", "candidates", "previews"):
        if role not in manifest["artifacts"]:
            continue
        try:
            raw = _artifact(evidence, manifest["artifacts"][role])
            if role == "temporal":
                view = _temporal(raw)
                resolution = framework_resolution(evidence.case_config, "A")
                if case["schema_version"] == 2 and (view["schema_version"] != 2 or view["temporal_resolution"]["cadence_hours"] != resolution["cadence_hours"]
                        or view["analysis"]["window_alignment"]["policy"] != resolution["alignment_policy"]):
                    raise ValueError("Temporal evidence does not match the case native cadence or boundary policy")
                if view["case_id"] != manifest["case_id"] or {k: view["analysis"][k] for k in ("start_utc", "end_utc")} != {k: case["temporal"][k] for k in ("start_utc", "end_utc")}:
                    raise ValueError("Temporal case/coverage mismatch")
                if view["parameters"] != dict(reference_days=case["rolling_reference"]["days"], threshold_multiplier=case["anomaly_detection"]["k"], min_reference_samples=case["rolling_reference"]["min_samples"]):
                    raise ValueError("Temporal detector configuration mismatch")
                location = view["location"]
                if location is None or {k: location["requested_"+k] for k in ("latitude", "longitude")} != case["tec_inputs"]["point"]:
                    raise ValueError("Temporal TEC point identity mismatch")
                evidence.temporal = view
            elif role == "historical":
                view = _historical(raw)
                summary = view["historical_summary"]
                from src.workflow.historical_case import historical_identity
                if (summary["summary_type"] != "case_historical_bc_reproduction" or summary["case_id"] != manifest["case_id"]
                        or historical_identity(load_case_from_summary(summary)) != historical_identity(evidence.case_config)):
                    raise ValueError("Historical evidence belongs to a different case/strategy")
                evidence.historical = summary
            else:
                if not all(evidence.status[key] == "validated_snapshot" for key in ("temporal", "historical")):
                    raise ValueError("Candidate validation requires both independent evidence types")
                history = _historical(_artifact(evidence, manifest["artifacts"]["historical"]))
                if role == "previews":
                    rebuilt = preview_anchor_based_daily_windows(evidence.temporal, history, case_event=_event(evidence.case_config))
                else:
                    rebuilt = plan_anchor_based_daily_windows(evidence.temporal, history, case_event=_event(evidence.case_config),
                        selected_cluster_ids=case["candidate_windows"]["selected_cluster_ids"], mode="retrospective")
                if canonical(raw) != canonical(rebuilt):
                    raise ValueError("Saved candidate derivation differs from case evidence")
                if role == "previews":
                    evidence.previews = raw
                else:
                    evidence.proposal = raw
            evidence.status[role] = "validated_snapshot"
        except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError):
            pass
    if all(evidence.status[key] == "validated_snapshot" for key in ("temporal", "historical")):
        evidence.status["temporal_historical"] = "validated_snapshot"
    if evidence.mode == "post_spatial" and "spatial" in manifest["artifacts"]:
        try:
            load_spatial(evidence, _artifact(evidence, manifest["artifacts"]["spatial"]))
            evidence.status["spatial"] = "validated_snapshot"
        except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError, EOFError, BadZipFile):
            evidence.arrays.clear()
    if evidence.mode == "post_spatial" and "epz" in manifest["artifacts"]:
        evidence.status["epz_diagnostic"] = "unavailable_or_invalid"
        if evidence.status.get("spatial") == "validated_snapshot":
            try:
                supplied = _artifact(evidence,manifest["artifacts"]["epz"])
                if canonical(supplied) != canonical(reviewed_epz_report(evidence)):
                    raise ValueError("Saved reviewed EPZ geometry differs from its case/spatial sources")
                evidence.epz_projection = supplied
                evidence.status["epz_diagnostic"] = "validated_snapshot"
            except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError):
                pass


def reviewed_epz_report(evidence):
    """Explicit case-reviewed descriptive circle or approved legacy relation.

    Reuses the established geometric primitives. A manually reviewed radius is
    not a validated physical TEC boundary, especially at extreme magnitudes.
    """
    import hashlib
    from examples.diagnose_afghanistan_epicentral_zone import great_circle_distances_km,center_membership,regional_summary
    case=evidence.case_config.to_dict()
    method=case["epz"]
    legacy = method["methodology"] == "legacy_magnitude_grid_center_reference_v1"
    if method["review_status"] != "researcher_reviewed" or method["methodology"] not in ("reviewed_grid_center_radius_v1", "legacy_magnitude_grid_center_reference_v1"):
        raise ValueError("A case-reviewed explicit grid-center methodology is required; no legacy mask or magnitude extrapolation is automatic")
    if legacy and (method["radius_km"] != 10.0 ** (0.43 * case["event"]["magnitude"])
                   or method["method_reference"] != "10.1007/BF00876083"):
        raise ValueError("Reviewed legacy radius must exactly reproduce the documented magnitude relation")
    a=evidence.arrays["A"]
    lat,lon=np.meshgrid(a["latitudes"],a["longitudes"],indexing="ij")
    distances=great_circle_distances_km(case["event"]["latitude"],case["event"]["longitude"],lat,lon)
    mask=center_membership(distances,method["radius_km"])
    return dict(record_type="case_epz_diagnostic",schema_version=1,case_id=case["case_id"],
        case_configuration_sha256=evidence.case_config.sha256,methodology=method,
        spatial_source=evidence.case_bundle["artifacts"]["spatial"],grid_shape=[71,73],
        mask_sha256=hashlib.sha256(mask.astype(np.uint8).tobytes()).hexdigest(),selected_grid_centers=int(mask.sum()),
        experiments={label:{p:_regional_counts(v[p+"_counts"],v[p+"_ratio"],mask,framework_resolution(evidence.case_config,"D")["cadence_hours"]) for p in ("positive","negative")} for label,v in evidence.arrays.items()},
        membership_scope="Researcher-reviewed grid-center reference geometry only",physical_influence_boundary_validated=False,
        magnitude_extrapolation_performed=legacy,human_review_required=True,
        **(dict(relation="R_km = 10 ** (0.43 * M)", magnitude=case["event"]["magnitude"],
                association_verified_by_membership=False, legacy_reference_only=True) if legacy else {}),
        limitations=method["limitations"]+["Grid-center counts are correlated, unweighted, and do not reproduce visual grid-cell overlap or establish causal attribution"])


def _regional_counts(counts, ratios, mask, cadence_hours):
    """Preserve counts while keeping native observations distinct from hours."""
    from examples.diagnose_afghanistan_epicentral_zone import regional_summary
    result = regional_summary(counts,ratios,mask)
    if cadence_hours != 1:
        result["grid_observation_occurrence_count_sum"] = result.pop("grid_hour_occurrence_count_sum")
        result.update(count_unit="grid-native-observation occurrences",cadence_hours=cadence_hours)
    return result


def load_case_from_summary(summary):
    from src.workflow.scientific_case import ScientificCase
    return ScientificCase.from_dict(summary["case_configuration"])


def load_spatial(evidence, report):
    from src.agent.scientific_evidence_tools import MAX_FILE_BYTES
    from examples.compare_afghanistan_mvp_spatial import _arrays, _differences
    from src.workflow.explicit_window import select_explicit_window

    case = evidence.case_config.to_dict()
    expected = dict(reference_days=case["rolling_reference"]["days"], k=framework_threshold(evidence.case_config, "D"), grid_orientation="canonical")
    resolution = framework_resolution(evidence.case_config, "D")
    if case["schema_version"] == 2:
        expected.update(samples_per_day=resolution["samples_per_day"], cadence_hours=resolution["cadence_hours"], temporal_interpolation="none")
    report_fields = {"record_type", "schema_version", "case_id", "case_configuration_sha256", "parameters", "experiments", "input_files", "execution_origin"}
    if (set(report) not in (report_fields, report_fields | {"verification"})
            or report["record_type"] != ("case_spatial_experiment" if set(report["experiments"]) == {"A"} else "case_spatial_comparison") or type(report["schema_version"]) is not int or report["schema_version"] != case["schema_version"]
            or report["case_id"] != evidence.case_config.case_id or report["case_configuration_sha256"] != evidence.case_config.sha256
            or report["parameters"] != expected or set(report["experiments"]) not in ({"A"}, {"A", "B"})
            or report["execution_origin"] != ("synthetic_fixture" if evidence.case_bundle["evidence_nature"] == "synthetic" else "saved_researcher_results")):
        raise ValueError("Spatial case/configuration/execution-origin mismatch")
    if type(report["input_files"]) is not list:
        raise ValueError("Spatial source input declarations are required")
    names = set()
    for source in report["input_files"]:
        if set(source) != {"filename", "sha256", "size_bytes"} or source["filename"] in names:
            raise ValueError("Ambiguous spatial input declarations")
        validate_binding(dict(artifact=source["filename"]+".json", sha256=source["sha256"], size_bytes=source["size_bytes"]), 1024*1024*1024)
        names.add(source["filename"])
    arrays, summaries, selections = {}, {}, {}
    for label, saved in report["experiments"].items():
        fields = {"window", "arrays", "selection_rationale", "selection_review_status"} | ({"native_alignment"} if case["schema_version"] == 2 else set())
        if set(saved) != fields or not saved["selection_rationale"].strip():
            raise ValueError("Saved spatial windows require explicit selection provenance")
        window = bounds(saved["window"])
        alignment = align_native_window(utc(window["start_utc"]).replace(tzinfo=None), utc(window["end_utc"]).replace(tzinfo=None),
            resolution["cadence_hours"], policy=resolution["alignment_policy"])
        if case["schema_version"] == 2 and saved["native_alignment"] != alignment:
            raise ValueError("Saved spatial native UTC alignment mismatch")
        if (window["start_utc"] < case["temporal"]["start_utc"] or window["end_utc"] > case["temporal"]["end_utc"]
                or saved["selection_review_status"] not in ("researcher_selected", "synthetic_fixture")):
            raise ValueError("Spatial window exceeds temporal coverage or lacks a recorded selection")
        pin = saved["arrays"]
        # Reuse the numeric NPZ/header reader; artifact identity rules for JSON
        # pins are checked using an inert suffix, never by opening that suffix.
        if set(pin) != {"artifact", "sha256", "size_bytes"} or not pin["artifact"].endswith(".npz"):
            raise ValueError("Spatial arrays require an NPZ identity")
        validate_binding(dict(pin, artifact=pin["artifact"]+".json"), MAX_FILE_BYTES)
        raw = evidence._read(pin["artifact"], pin)
        a = evidence._npz(raw)
        if set(a) != {"positive_counts", "negative_counts", "positive_ratio", "negative_ratio", "latitudes", "longitudes", "window_steps", "ratio_denominator", "target_input_finite_counts", "initial_reference_input_finite_counts"}:
            raise ValueError("Unexpected spatial arrays")
        w = select_explicit_window(window["start_utc"], window["end_utc"])
        checked = _arrays(SimpleNamespace(**(a | dict(window_steps=int(a["window_steps"])))), w,
                          {key: a[key] for key in ("target_input_finite_counts", "initial_reference_input_finite_counts")},
                          cadence_hours=resolution["cadence_hours"], reference_days=case["rolling_reference"]["days"], alignment_policy=resolution["alignment_policy"])
        if any(not np.array_equal(a[key], checked[key]) for key in a):
            raise ValueError("Spatial count/ratio/grid mismatch")
        arrays[label] = a
        summaries[label] = dict(window=window, parameters=expected, input_files=report["input_files"],
                                historical_reference_checks=None, selection_rationale=saved["selection_rationale"])
        if case["schema_version"] == 2:
            summaries[label]["native_alignment"] = alignment
        selections[label] = dict(selection_mode="recorded_explicit", cluster_id=None)
    evidence.arrays, evidence.summaries, evidence.selections = arrays, summaries, selections
    if "verification" in report:
        from src.workflow.spatial_summary_export import _maximum_anomaly
        verified = _artifact(evidence, report["verification"])
        if (verified.get("record_type") != "offline_saved_spatial_verification" or verified.get("passed") is not True
                or verified.get("case_id") != case["case_id"] or set(arrays) != {"A"}
                or verified["parameters"]["k"] != expected["k"]
                or verified["parameters"]["reference_days"] != expected["reference_days"]
                or verified["peaks"] != {p:_maximum_anomaly(arrays["A"][p+"_ratio"],arrays["A"]["latitudes"],arrays["A"]["longitudes"],grid_orientation="canonical") for p in ("positive","negative")}
                or verified["native_alignment"] != summaries["A"].get("native_alignment")):
            raise ValueError("Spatial verification receipt differs from saved experiment")
        a = arrays["A"]
        n, r = int(a["ratio_denominator"]), expected["reference_days"] * resolution["samples_per_day"]
        quality = dict(target_missing_grid_observations=int(n*71*73-a["target_input_finite_counts"].sum()),
            initial_reference_missing_grid_observations=int(r*71*73-a["initial_reference_input_finite_counts"].sum()),
            target_grid_positions_with_missing_inputs=int(np.count_nonzero(a["target_input_finite_counts"]<n)),effective_detector_valid_counts=None)
        from examples.diagnose_afghanistan_epicentral_zone import great_circle_distances_km
        i = int(np.argmin(abs(a["latitudes"]-case["event"]["latitude"])))
        j = int(np.argmin(abs((a["longitudes"]-case["event"]["longitude"]+180)%360-180)))
        nearest = dict(latitude=float(a["latitudes"][i]),longitude=float(a["longitudes"][j]),
            distance_km=float(great_circle_distances_km(case["event"]["latitude"],case["event"]["longitude"],a["latitudes"][i],a["longitudes"][j])),
            **{key:float(a[key][i,j]) for key in ("positive_counts","negative_counts","positive_ratio","negative_ratio")})
        for supplied, actual in ((verified["quality"],quality),(verified["nearest_epicentral_grid"],nearest)):
            if any(key in supplied and canonical(supplied[key])!=canonical(value) for key,value in actual.items()):
                raise ValueError("Spatial verification receipt contradicts saved cell/availability values")
        summaries["A"]["source_verification"] = {k:verified[k] for k in
            ("original_run_artifacts", "plan_sha256", "quality", "nearest_epicentral_grid", "detector_verification_scope")}
    evidence.differences = _differences(arrays["A"], arrays["B"]) if "B" in arrays else {}
    evidence.statistics = {key: dict(minimum=float(v.min()), maximum=float(v.max()), mean=float(v.mean()), changed_cells=int(np.count_nonzero(v)))
                           for key, v in evidence.differences.items() if key.endswith("_b_minus_a") and v.ndim == 2}


def _peaks(evidence, a):
    peaks = evidence._peaks(a)
    for item in peaks.values():
        item["tied_peak_cells"] = len(item["maximum_grid_points"])
        item["maximum_grid_points"] = item["maximum_grid_points"][:8]
    return peaks


def dispatch(evidence, name, args):
    """Return existing tool shapes with case identity and explicit review state."""
    from src.agent.scientific_evidence_tools import compact
    from src.workflow.explicit_window import select_explicit_window
    from examples.diagnose_afghanistan_epicentral_zone import great_circle_distances_km, regional_summary

    case = evidence.case_config.to_dict()
    if name == "get_case_configuration":
        return dict(configuration=case, configuration_sha256=evidence.case_config.sha256,
                    scientific_evidence_roles=scientific_roles(evidence),
                    scientific_selection="Configuration is explicit context, not execution approval"), []
    if name == "get_epz_diagnostic_summary":
        if evidence.status.get("epz_diagnostic")=="validated_snapshot":
            refs=evidence._refs(evidence.case_binding["artifact"],evidence.case_bundle["artifacts"]["epz"]["artifact"])
            return evidence.epz_projection,refs
        return dict(case_id=case["case_id"], methodology=case["epz"],
                    scientific_interpretation_allowed=False,
                    scope="Methodology review status only; no saved reviewed EPZ mask was supplied; regional boxes and distances are independent diagnostics"), []
    role = REQUIRED.get(name)
    refs = evidence._refs(evidence.case_binding["artifact"]) if evidence.case_binding["artifact"] in evidence.sources else []
    if role is not None:
        refs += evidence._refs(evidence.case_bundle["artifacts"][role]["artifact"])
    if name == "get_evidence_inventory":
        indices = dict(Kp="unavailable", Dst="unavailable", F10_7="unavailable")
        if evidence.status.get("space_weather") == "validated_snapshot":
            summary = evidence.reasoning_views["space_weather"]["report"]["summary"]
            indices = {label: "validated_snapshot" if summary[key]["available_hourly_rows"] else "no_observations"
                       for label, key in (("Kp", "kp"), ("Dst", "dst"), ("F10_7", "f107"))}
        return dict(case_id=case["case_id"], mode=evidence.mode, availability=evidence.status, external_indices=indices,
                    available_spatial_experiments=sorted(evidence.arrays), spatial_comparison_available=len(evidence.arrays)==2,
                    evidence_nature=None if evidence.case_bundle is None else evidence.case_bundle["evidence_nature"], epz_review_status=case["epz"]["review_status"],
                    verification="Snapshot consistency only; synthetic implementation evidence is not real-case scientific validation"), refs
    if name == "get_temporal_summary":
        result = dict(**{k: evidence.temporal[k] for k in ("analysis", "counts", "parameters", "location", "input_time_convention")},
                    case_id=case["case_id"], confirmed_event=case["event"], scientific_input_coordinates=case["tec_inputs"]["point"])
        if evidence.temporal["schema_version"] == 2:
            from src.workflow.temporal_alignment import build_cross_framework_alignment
            from src.workflow.pre_spatial_evidence import build_temporal_case_summary
            result["temporal_resolution"] = evidence.temporal["temporal_resolution"]
            result["cross_framework_alignment"] = build_cross_framework_alignment(evidence.temporal,
                case["event"]["time_utc"], anchors=None if getattr(evidence, "historical", None) is None else evidence.historical["clustering"]["temporal_anchors"])
            alignment = result["cross_framework_alignment"]
            epochs = alignment.pop("native_epochs_utc")
            alignment.update(native_epoch_count=len(epochs),first_native_epoch_utc=epochs[0],last_native_epoch_utc=epochs[-1],
                timestamp_access="Complete epochs are in the pinned temporal artifact; inspect_anomaly_interval reads native rows")
            descriptive = build_temporal_case_summary(evidence.case_config,evidence.temporal)
            result.update(locations=descriptive["locations"],quality=descriptive["quality"],
                daily_observations=[{k:r[k] for k in ("date_utc","positive","negative","valid_normal","unclassifiable",
                    "missing_observations","expected_observations","quality_complete")} for r in descriptive["daily_observations"]])
            if getattr(evidence, "historical", None) is not None:
                refs += evidence._refs(evidence.case_bundle["artifacts"]["historical"]["artifact"])
        return result, refs
    if name == "inspect_temporal_window_page":
        from .temporal_window_pages import inspect_page
        return inspect_page(evidence, args), refs
    if name == "inspect_anomaly_interval":
        w = bounds(args)
        coverage = evidence.bundle["analysis_coverage"]
        if w["start_utc"] < coverage["start_utc"] or w["end_utc"] > coverage["end_utc"]:
            raise ValueError("Temporal interval exceeds case coverage")
        key = "observations" if evidence.temporal["schema_version"] == 2 else "hourly"
        rows = [{k: h[k] for k in ("timestamp_utc", "classification", "anomaly_code")}
                for h in evidence.temporal[key] if w["start_utc"] <= h["timestamp_utc"] <= w["end_utc"]]
        result = dict(window=w, **{key: rows})
        if evidence.temporal["schema_version"] == 2:
            resolution = framework_resolution(evidence.case_config, "A")
            result.update(native_alignment=align_native_window(
                utc(w["start_utc"]).replace(tzinfo=None), utc(w["end_utc"]).replace(tzinfo=None),
                resolution["cadence_hours"], policy=resolution["alignment_policy"]),
                counts={label: sum(row["classification"] == label for row in rows)
                        for label in ("positive", "negative", "valid_normal", "unclassifiable")},
                saved_observation_count=len(rows),
                temporal_interpolation="none", scope="Saved Framework A observations only; no spatial calculation")
        return result, refs
    if name == "get_historical_context":
        h = evidence.historical
        plan = h["reference_selection"]
        plan_view = {key: value for key,value in plan.items() if key not in ("catalog_events", "selected_events", "excluded_events")}
        plan_view.update(excluded_event_count=len(plan["excluded_events"]), first_excluded_events=plan["excluded_events"][:8],
                         detailed_selection="Complete catalog and excluded footprints are retained in the pinned historical artifact")
        result = dict(case_id=case["case_id"], configuration=h["configuration"], reference_selection=plan_view,
                    n_selected_events=h["earthquake_selection"]["n_selected_events"], n_catalog_events=h["earthquake_selection"]["n_catalog_events"],
                    silhouette=h["clustering"]["silhouette"], significant_cells=h["clustering"]["n_significant_cells"],
                    anchors=h["clustering"]["temporal_anchors"], population_baseline=h["population_baseline"],
                    original_observation_quality="unknown", original_interpolation_history="declared in source provenance")
        result["statistical_significance"] = h["statistical_significance"]
        result["statistical_result_scope"] = (
            "Saved One-Proportion Z-Test significance masks/cells and configured critical_z; "
            "raw per-cell Z-score arrays were not saved in this summary and are not reconstructed here. "
            "Full-window post-event cells are historical context, not pre-event candidate evidence.")
        return result, refs
    if name == "list_candidate_windows":
        if "previews" in evidence.case_bundle["artifacts"] and evidence.status.get("previews") != "validated_snapshot":
            raise ValueError("Declared candidate previews failed independent validation")
        p = getattr(evidence, "previews", evidence.proposal)
        keys = ("anchor", "anchor_date_utc", "status", "reason", "candidate_window", "backward_stop", "forward_stop")
        if evidence.status.get("previews") == "validated_snapshot":
            keys += ("anchor_day_evidence", "candidate_counts", "evidence_role", "selected")
            refs += evidence._refs(evidence.case_bundle["artifacts"]["previews"]["artifact"])
        return dict(policy_name=p["policy_name"], scientific_rule=p["scientific_rule"], data_quality_rule=p["data_quality_rule"],
                    candidates=[{key: r.get(key) for key in keys} for r in p["anchor_reports"]],
                    scientific_evidence_roles=scientific_roles(evidence),
                    historical_reference=case["candidate_windows"]["published_reference"], authority="Review-only candidates; an anchor is not a complete window or execution approval"), refs
    spatial = evidence.case_bundle["artifacts"]["spatial"]["artifact"]
    report = evidence.raw[spatial]
    from src.agent.scientific_evidence_tools import strict_json
    refs += evidence._refs(*(s["arrays"]["artifact"] for s in strict_json(report)["experiments"].values()))
    if "verification" in strict_json(report):
        refs += evidence._refs(strict_json(report)["verification"]["artifact"])
    if name == "get_spatial_experiment_summary":
        label = args["experiment"]
        s, a = evidence.summaries[label], evidence.arrays[label]
        return dict(experiment=label, window=s["window"], parameters=s["parameters"], peaks=_peaks(evidence, a),
                    ratio_denominator=int(a["ratio_denominator"]), selection_origin="Saved explicit researcher record, not an Agent selection or authenticated approval",
                    selection_rationale=s["selection_rationale"], effective_detector_valid_counts=None,
                    **(dict(source_verification=s["source_verification"]) if "source_verification" in s else {}),
                    **(dict(native_alignment=s["native_alignment"], ratio_denominator_unit="native target observations") if "native_alignment" in s else {})), refs
    if name == "compare_spatial_experiments":
        if len(evidence.arrays) != 2:
            return dict(case_id=case["case_id"],status="not_applicable", available_experiments=sorted(evidence.arrays),
                        reason="One saved selected experiment; no comparison or alternative result exists"), refs
        return dict(case_id=case["case_id"], direction="B minus A", ratio_difference_unit="percentage_points", statistics=evidence.statistics,
                    denominators={key: int(a["ratio_denominator"]) for key, a in evidence.arrays.items()},
                    effective_detector_valid_counts=None, scope="Descriptive saved grid differences; no window selection or EPZ interpretation"), refs
    a = evidence.arrays["A"]
    if name == "get_spatial_region_summary":
        region = region_bounds(args)
        lat, lon = np.meshgrid(a["latitudes"], a["longitudes"], indexing="ij")
        mask = (lat >= region["latitude_min"]) & (lat <= region["latitude_max"]) & (lon >= region["longitude_min"]) & (lon <= region["longitude_max"])
        return dict(candidate_region=region, selected_grid_centers=int(mask.sum()), region_is_epz=False,
                    experiments={label: {p: _regional_counts(values[p+"_counts"], values[p+"_ratio"], mask,framework_resolution(evidence.case_config,"D")["cadence_hours"]) for p in ("positive", "negative")}
                                 for label, values in evidence.arrays.items()},
                    limitations=["Unweighted grid-center summaries are not area coverage, significance tests or approved EPZ membership"]), refs
    i = int(np.argmin(abs(a["latitudes"]-args["latitude"])))
    j = int(np.argmin(abs((a["longitudes"]-args["longitude"]+180) % 360-180)))
    actual = dict(latitude=float(a["latitudes"][i]), longitude=float(a["longitudes"][j]))
    if name == "inspect_spatial_distance":
        distance = float(great_circle_distances_km(case["event"]["latitude"], case["event"]["longitude"], actual["latitude"], actual["longitude"]))
        membership=None
        if evidence.status.get("epz_diagnostic")=="validated_snapshot":
            membership=distance <= case["epz"]["radius_km"]
            refs+=evidence._refs(evidence.case_bundle["artifacts"]["epz"]["artifact"])
        return dict(requested_coordinates=args, actual_grid=actual, distance_from_epicenter_km=distance,
                    method="Wrapped spherical haversine; Earth radius 6371.0088 km", epz_membership=membership,
                    epz_review_status=case["epz"]["review_status"], interpretation="Distance only, independent of any preparation-zone mask"), refs
    fields = ("positive_counts", "negative_counts", "positive_ratio", "negative_ratio", "target_input_finite_counts", "initial_reference_input_finite_counts")
    return dict(requested_coordinates=args, actual_grid=actual, ratio_unit="percent",
                experiments={label: dict(**{key: v[key][i, j].item() for key in fields}, ratio_denominator=int(v["ratio_denominator"])) for label, v in evidence.arrays.items()},
                differences_b_minus_a=({key: evidence.differences[key+"_b_minus_a"][i, j].item() for key in fields} if evidence.differences else None),
                effective_detector_valid_counts=None), refs
