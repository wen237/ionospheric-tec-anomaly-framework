"""Bind already verified single-experiment results; no framework/model execution."""
import argparse
from datetime import timedelta
from pathlib import Path

import numpy as np

from src.workflow.saved_spatial_verification import read, pin, require
from src.workflow.scientific_case import ScientificCase, utc
from src.workflow.case_evidence_export import save_case_evidence, write_json
from src.workflow.window_planning import _temporal, _historical, plan_anchor_based_daily_windows
from src.agent.scientific_evidence_tools import EvidenceTools, compact, MAX_TOOL_BYTES
from src.agent.fact_registry import FactRegistry, PROTOCOL


def build_post_spatial_bundle(run_dir, plan_path, verification_path, pre_root, selection_path, output_root):
    run,pre,root = map(Path,(run_dir,pre_root,output_root))
    plan, verification, selection = map(read,(plan_path,verification_path,selection_path))
    require(verification["passed"] is True and verification["case_id"] == selection["case_id"], "Validated verification and selection are required")
    require(selection == plan["selection"] and selection["evidence_role"] == "researcher_approved_selection", "Researcher selection lineage mismatch")
    require(plan["window"] == selection["window"], "Selected window mismatch")
    require(pin(plan_path)["sha256"] == verification["plan_sha256"], "Reviewed plan lineage mismatch")
    for name, expected in verification["original_run_artifacts"].items():
        require(pin(run/name) == expected, "Verified original run changed")
    binding = read(pre/"pre_spatial_v2/manifest_binding.json")
    manifest_path = pre/binding["artifact"]
    require(pin(manifest_path) == {k:binding[k] for k in ("sha256","size_bytes")}, "Pre-Spatial binding mismatch")
    manifest = read(manifest_path)
    require(manifest["case_configuration_sha256"] == plan["case_configuration_sha256"], "Original case provenance mismatch")
    raw = {}
    for role, declaration in manifest["artifacts"].items():
        p=pre/declaration["artifact"]
        require(pin(p) == {k:declaration[k] for k in ("sha256","size_bytes")}, "Saved framework input hash mismatch")
        raw[role] = read(p)
    d = plan["case_configuration"]
    d["spatial"]["windows"] = [selection["window"]]
    d["candidate_windows"]["selected_cluster_ids"] = [selection["cluster_id"]]
    d["candidate_windows"]["review_status"] = "researcher_selected"
    d["epz"].update(methodology="legacy_magnitude_grid_center_reference_v1",review_status="researcher_reviewed",
        radius_km=plan["epz"]["radius_km"],method_reference=plan["epz"]["method_reference"],
        limitations=plan["epz"]["limitations"]+[
            "The -180/+180 grid endpoints duplicate one physical meridian; counts are stored grid positions, not physical area.",
            "No scientific spatial-consistency pass/fail is inferred from descriptive membership; final framework interpretation requires researcher review."])
    case = ScientificCase.from_dict(d)
    candidates = plan_anchor_based_daily_windows(_temporal(raw["temporal"]),_historical(raw["historical"]),
        case_event=dict(case_id=case.case_id,**{k:case.event[k] for k in ("event_id","time_utc","source_reference")}),
        selected_cluster_ids=[selection["cluster_id"]],mode="retrospective")
    with np.load(run/"spatial_arrays.npz",allow_pickle=False) as z:
        arrays = {k:z[k].copy() for k in ("positive_counts","negative_counts","positive_ratio","negative_ratio",
            "latitudes","longitudes","ratio_denominator","target_input_finite_counts","initial_reference_input_finite_counts")}
    arrays["window_steps"] = arrays["ratio_denominator"].copy()  # Checked native count, not elapsed hours.
    root.mkdir(parents=True,exist_ok=False)
    verified_pin = dict(artifact="source_verification.json",**write_json(root/"source_verification.json",verification))
    weather_binding = read(pre/"pre_spatial_v2/reasoning_bindings.json")["space_weather"]
    weather_source = pre/weather_binding["artifact"]
    require(pin(weather_source)=={k:weather_binding[k] for k in ("sha256","size_bytes")}, "Saved weather mismatch")
    with (root/"space_weather.json").open("xb") as f:f.write(weather_source.read_bytes())
    reasoning = dict(space_weather=dict(artifact="space_weather.json",**pin(root/"space_weather.json")))
    spatial = dict(input_files=[dict(filename=Path(v["path"]).name,**{k:v[k] for k in ("sha256","size_bytes")}) for v in plan["original_inputs"]],
        verification=verified_pin,experiments=dict(A=dict(window=selection["window"],arrays=arrays,
            selection_rationale=selection["selection_rationale"],selection_review_status="researcher_selected")))
    bundle = save_case_evidence(case,root,root/"post_spatial_v1",temporal=raw["temporal"],historical=raw["historical"],
        candidates=candidates,previews=raw["previews"],spatial=spatial,include_reviewed_epz=True)
    tools = EvidenceTools(root,"post_spatial",case_config=case,case_bundle_binding=bundle,reasoning_bindings=reasoning)
    require(all(tools.status.get(k)=="validated_snapshot" for k in
        ("temporal","historical","candidates","previews","spatial","epz_diagnostic","space_weather")), "Post-Spatial evidence failed independent validation")
    require(set(tools.arrays)=={"A"} and not tools.differences, "A second experiment or fabricated differences appeared")
    write_json(root/"reasoning_bindings.json",reasoning)
    write_json(root/"researcher_selection.json",selection)
    write_json(root/"source_lineage.json",dict(original_case_configuration_sha256=plan["case_configuration_sha256"],
        derived_case_configuration_sha256=case.sha256, configuration_changes=["Approved selected cluster/window", "Approved legacy EPZ descriptive method"],
        original_pre_spatial_manifest=binding,verified_original_run_artifacts=verification["original_run_artifacts"],
        original_arrays=pin(run/"spatial_arrays.npz"),saved_projection=bundle,
        projection_changes="Numerical arrays unchanged; checked native count copied to required window_steps scalar; raw timestamps/distances/membership retained in original source and pinned verification",
        scientific_frameworks_recomputed=False,model_called=False,scientific_approval=False))
    write_json(root/"readiness.json",dict(record_type="post_spatial_saved_evidence_readiness",ready_for_offline_agent_review=True,
        citation_protocol=PROTOCOL,availability=tools.status,selected_experiments=["A"],spatial_comparison_available=False,
        candidate_selection=selection["window"],case_binding=bundle,reasoning_bindings=reasoning,
        paid_evaluation_authorized=False,scientific_approval=False,execution_eligible=False,
        limitations=["Descriptive EPZ is not a scientific pass/fail criterion", "Actual framework-level interpretation remains for researcher review", "Effective detector-valid counts were not saved and are not reconstructed"]))
    return tools


def inspect_fact_interface(tools, output):
    """Eight genuine bounded read-only retrievals; no model/assessment execution."""
    registry,results,views=FactRegistry(),{},{}
    selected_window = tools.summaries["A"]["window"]
    first = utc(selected_window["start_utc"])
    local_weather_window = dict(start_utc=selected_window["start_utc"],
        end_utc=min(first+timedelta(hours=23),utc(selected_window["end_utc"])).strftime("%Y-%m-%dT%H:00:00Z"))
    sequence=[("get_temporal_summary",{}),("get_historical_context",{}),("list_candidate_windows",{}),
        ("get_spatial_experiment_summary",dict(experiment="A")),("get_epz_diagnostic_summary",{}),
        ("get_space_weather_summary",{}),
        ("inspect_space_weather_interval",local_weather_window),
        ("get_spatial_region_summary",dict(latitude_min=-87.5,latitude_max=-60,longitude_min=-180,longitude_max=180))]
    for i,(name,args) in enumerate(sequence,1):
        rid="R"+str(i)
        result=tools.call(name,compact(args))
        require(result.get("ok") is True, "Read-only tool unavailable: "+name+" "+str(result))
        results[rid]=result
        views[rid]=registry.register_result(rid,result,tool_name=name,maximum_bytes=MAX_TOOL_BYTES)
    for f in registry.snapshot()["facts"]:
        registry.resolve(f["fact_id"],results)
    from src.agent.scientific_review_agent import _abstention,_check_assessment
    proposed=_abstention("Offline interface contract check only; no model or scientific decision was performed.")
    proposed["citation_protocol"]=PROTOCOL
    proposed["observed_facts"]=[dict(fact_id=registry.fact_id_for(rid,pointer)) for rid,pointer in
        (("R4","/data/peaks/positive/maximum_ratio_percent"),
         ("R4","/data/source_verification/nearest_epicentral_grid/positive_counts"),
         ("R5","/data/methodology/radius_km"))]
    checked,flags=_check_assessment(proposed,results,tools,fact_registry=registry)
    require(not flags,"Fact-ID contract validation failed")
    out=Path(output)
    write_json(out/"retrieved_tool_results.json",results)
    write_json(out/"model_fact_views.json",views)
    write_json(out/"fact_registry_snapshot.json",registry.snapshot())
    write_json(out/"fact_interface_check.json",dict(protocol=PROTOCOL,tools_retrieved=len(results),registered_facts=len(registry.snapshot()["facts"]),
        model_called=False,frameworks_recomputed=False,validator_flags=flags,checked_observed_facts=checked["observed_facts"],
        model_view_bytes={rid:len(compact(view).encode()) for rid,view in views.items()},scientific_approval=False))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("run-dir","plan","verification","pre-root","selection","output-root"):
        parser.add_argument("--"+arg,type=Path,required=True)
    a=parser.parse_args(argv)
    tools=build_post_spatial_bundle(a.run_dir,a.plan,a.verification,a.pre_root,a.selection,a.output_root)
    inspect_fact_interface(tools,a.output_root)
    print("Single-experiment Post-Spatial evidence and Fact-ID interface validated offline.")


if __name__ == "__main__":
    main()
