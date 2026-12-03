"""Shared case APIs over explicitly synthetic science; no D or live LLM calls."""

from copy import deepcopy
import shutil
import socket

import numpy as np
import pytest

from examples.demonstrate_case_generalization import make_fixture_bundle,demonstrate
from src.workflow.scientific_case import ScientificCase,canonical,decode,load_case
from src.workflow.case_evidence_export import save_case_evidence,save_case_window_investigation,write_json
from src.workflow.space_weather_evidence import metadata
from src.agent.scientific_evidence_tools import EvidenceTools
from src.agent.scientific_review_agent import _abstention,_check_assessment,AssessmentValidationError


@pytest.fixture(scope="module")
def cases(tmp_path_factory):
    root=tmp_path_factory.mktemp("synthetic-case-evidence")
    return {case_id:make_fixture_bundle(case_id,root/case_id) for case_id in ("afghanistan_2022","tohoku_2011")}


def evidence(data,mode="post_spatial",**kwargs):
    return EvidenceTools(data["root"],mode,case_config=data["case"],case_bundle_binding=data["binding"],**kwargs)


@pytest.mark.parametrize("case_id,hours,events",[("afghanistan_2022",744,5),("tohoku_2011",360,4)])
def test_same_interfaces_preserve_case_scientific_values(cases,case_id,hours,events):
    e=evidence(cases[case_id])
    assert all(e.status[key]=="validated_snapshot" for key in ("temporal","historical","candidates","spatial"))
    inventory=e.call("get_evidence_inventory","{}")
    assert inventory["data"]["case_id"]==case_id
    assert inventory["data"]["evidence_nature"]=="synthetic"
    analysis=e.call("get_temporal_summary","{}")["data"]["analysis"]
    assert analysis["expected_observations" if case_id=="tohoku_2011" else "expected_hours"]==hours
    h=e.call("get_historical_context","{}")["data"]
    assert h["n_selected_events"]==events and h["n_selected_events"]!=74
    assert h["reference_selection"]["strategy"]=="pre_event_only"
    config=e.call("get_case_configuration","{}")["data"]
    assert config["configuration"]["case_id"]==case_id
    cadence=2 if case_id=="tohoku_2011" else 1
    assert e.call("get_spatial_experiment_summary",'{"experiment":"A"}')["data"]["ratio_denominator"]==48//cadence
    assert e.call("get_spatial_experiment_summary",'{"experiment":"B"}')["data"]["ratio_denominator"]==72//cadence
    assert e.call("compare_spatial_experiments","{}")["data"]["direction"]=="B minus A"


def test_case_identity_and_configuration_hash_prevent_cross_case_substitution(cases):
    afghan,tohoku=(cases[k] for k in ("afghanistan_2022","tohoku_2011"))
    wrong=EvidenceTools(afghan["root"],"post_spatial",case_config=tohoku["case"],case_bundle_binding=afghan["binding"])
    assert wrong.bundle is None
    assert wrong.call("get_temporal_summary","{}")["error"]=="evidence_unavailable"
    assert wrong.call("get_evidence_inventory","{}")["data"]["case_id"]=="tohoku_2011"
    with pytest.raises(ValueError,match="explicit"):
        EvidenceTools(afghan["root"],"pre_spatial",case_config="tohoku_2011")
    d=tohoku["case"].to_dict()
    d["tec_inputs"]["point"]["latitude"]=36.5
    wrong=EvidenceTools(tohoku["root"],"pre_spatial",case_config=ScientificCase.from_dict(d),case_bundle_binding=tohoku["binding"])
    assert wrong.bundle is None


def test_modified_afghanistan_configuration_cannot_silently_use_legacy_evidence(tmp_path):
    d=load_case("afghanistan_2022").to_dict()
    d["anomaly_detection"]["k"]=2.0
    with pytest.raises(ValueError,match="Modified Afghanistan"):
        EvidenceTools(tmp_path/"not-looked-up","pre_spatial",case_config=ScientificCase.from_dict(d))


def test_temporal_and_historical_remain_separate_when_other_case_history_is_substituted(cases,tmp_path):
    source=cases["tohoku_2011"]
    root=tmp_path/"evidence"
    shutil.copytree(source["root"],root)
    manifest=decode((root/source["binding"]["artifact"]).read_bytes())
    afghan_manifest=decode((cases["afghanistan_2022"]["root"]/cases["afghanistan_2022"]["binding"]["artifact"]).read_bytes())
    raw=(cases["afghanistan_2022"]["root"]/afghan_manifest["artifacts"]["historical"]["artifact"]).read_bytes()
    (root/"wrong_history.json").write_bytes(raw)
    manifest["artifacts"]["historical"]=dict(artifact="wrong_history.json",**metadata(raw))
    path=root/"bundle"/"case_manifest.json"
    path.write_text(canonical(manifest),encoding="utf-8")
    pin=dict(artifact="bundle/case_manifest.json",**metadata(path.read_bytes()))
    e=EvidenceTools(root,"post_spatial",case_config=source["case"],case_bundle_binding=pin)
    assert e.status["temporal"]=="validated_snapshot"
    assert e.status["historical"]=="unavailable_or_invalid"
    assert e.call("get_temporal_summary","{}")["ok"] is True
    assert e.call("get_historical_context","{}")["error"]=="evidence_unavailable"
    assert e.call("list_candidate_windows","{}")["error"]=="evidence_unavailable"


def test_pre_spatial_never_reads_spatial_or_epz_paths(cases,monkeypatch):
    original=EvidenceTools._path
    def checked(self,identity):
        assert "spatial" not in identity and "epz_diagnostic" not in identity
        return original(self,identity)
    monkeypatch.setattr(EvidenceTools,"_path",checked)
    e=evidence(cases["tohoku_2011"],"pre_spatial")
    assert "spatial" not in e.status
    assert e.call("inspect_spatial_distance",'{"latitude":38.297,"longitude":142.373}')["error"]=="tool_not_allowed"
    assert e.call("get_temporal_summary","{}")["ok"]


def test_distances_and_candidate_regions_do_not_apply_unreviewed_epz(cases):
    e=evidence(cases["tohoku_2011"])
    distance=e.call("inspect_spatial_distance",'{"latitude":38.297,"longitude":142.373}')["data"]
    assert distance["actual_grid"]==dict(latitude=37.5,longitude=140.0)
    assert distance["distance_from_epicenter_km"]>0
    assert distance["epz_membership"] is None
    epz=e.call("get_epz_diagnostic_summary","{}")["data"]
    assert epz["methodology"]["radius_km"] is None
    assert epz["scientific_interpretation_allowed"] is False
    region=e.call("get_spatial_region_summary",canonical(dict(latitude_min=35,latitude_max=40,longitude_min=135,longitude_max=145)))["data"]
    assert region["selected_grid_centers"]==9
    assert region["region_is_epz"] is False


@pytest.mark.parametrize("text",["The nearest grid is inside the EPZ.","Although unreviewed, the grid is within the EPZ.","The validated EPZ contains the observations."])
def test_unreviewed_epz_interpretations_are_advisory(cases,text):
    e=evidence(cases["tohoku_2011"])
    result=e.call("inspect_spatial_distance",'{"latitude":38.297,"longitude":142.373}')
    ref=dict(result_id="R1",pointer="/data/distance_from_epicenter_km")
    proposed=_abstention("Researcher review is required.")
    proposed["observed_facts"]=[dict(**ref,value_json=canonical(result["data"]["distance_from_epicenter_km"]))]
    proposed["scientific_inferences"]=[dict(text=text,evidence=[ref])]
    checked,flags=_check_assessment(proposed,{"R1":result},e)
    assert not flags and checked['scientific_inferences'][0]['text']==text
    assert checked['scientific_review_issues'][0]['code']=='unreviewed_epz_interpretation'


def test_reviewed_case_specific_geometry_requires_its_own_method_and_sources(cases,tmp_path):
    source=cases["tohoku_2011"]
    old=evidence(source)
    d=source["case"].to_dict()
    d["epz"].update(methodology="reviewed_grid_center_radius_v1",review_status="researcher_reviewed",radius_km=200.0,
                    method_reference="synthetic:explicit-method-review; not a real Tohoku decision")
    case=ScientificCase.from_dict(d)
    spatial=dict(input_files=[],experiments={label:dict(window=old.summaries[label]["window"],arrays=a,
        selection_rationale="Copied synthetic saved arrays, no D rerun",selection_review_status="synthetic_fixture") for label,a in old.arrays.items()})
    context=decode(old.raw[old.case_bundle["artifacts"]["historical"]["artifact"]])
    root=tmp_path/"reviewed"
    root.mkdir()
    # Changing only EPZ review metadata can reuse untouched historical evidence.
    pin=save_case_evidence(case,root,root/"bundle",temporal=old.temporal,historical=context,candidates=old.proposal,
                           spatial=spatial,evidence_nature="synthetic",include_reviewed_epz=True)
    e=EvidenceTools(root,"post_spatial",case_config=case,case_bundle_binding=pin)
    assert e.status["epz_diagnostic"]=="validated_snapshot"
    report=e.call("get_epz_diagnostic_summary","{}")["data"]
    assert report["methodology"]["radius_km"]==200.0
    assert report["physical_influence_boundary_validated"] is False
    assert report["magnitude_extrapolation_performed"] is False
    assert e.call("inspect_spatial_distance",'{"latitude":38.297,"longitude":142.373}')["data"]["epz_membership"] is False
    with pytest.raises(ValueError,match="reviewed"):
        save_case_evidence(source["case"],root,root/"unapproved",spatial=spatial,evidence_nature="synthetic",include_reviewed_epz=True)


def test_reasoning_tools_and_case_isolation(cases,tmp_path):
    source=cases["tohoku_2011"]
    e=evidence(source)
    window_pin=save_case_window_investigation(e,source["snapshot"],source["root"]/"window_for_test")
    loaded=evidence(source,reasoning_bindings=dict(window_sensitivity=window_pin))
    result=loaded.call("get_window_contribution_summary","{}")
    assert result["ok"] and result["data"]["case_id"]=="tohoku_2011"
    assert result["data"]["evidence_nature"]=="synthetic"
    assert result["data"]["baseline"]["inclusive_hours"]==48
    assert result["data"]["extended"]["inclusive_hours"]==72
    assert result["data"]["contribution"]["negative"]["lower_additional_anomaly_rate_than_baseline"] is True
    with pytest.raises(ValueError,match="Post-Spatial"):
        evidence(source,"pre_spatial",reasoning_bindings=dict(window_sensitivity=window_pin))


@pytest.mark.parametrize("case_id",["afghanistan_2022","tohoku_2011"])
def test_offline_agent_demonstration_no_framework_d_or_network(tmp_path,monkeypatch,case_id):
    def forbidden(*args,**kwargs):
        raise AssertionError("Case demonstration attempted Framework D or network")
    from src.spatial_verification import spatial_anomaly
    monkeypatch.setattr(spatial_anomaly,"compute_spatial_anomalies",forbidden)
    monkeypatch.setattr(spatial_anomaly,"compute_hourly_spatial_anomalies",forbidden)
    monkeypatch.setattr(socket,"create_connection",forbidden)
    target=demonstrate(case_id,tmp_path/case_id)
    run=decode((target/"scientific_assessment.json").read_bytes())
    assert run["case_id"]==case_id
    assert run["status"]=="submitted_for_researcher_review"
    assert not run["flags"] and not run["model"]["live"] and not run["execution_eligible"]
    assert len(run["assessment"]["follow_up_experiments"])==1
    assert all(item["data"]["evidence_nature"]=="synthetic" for item in run["evidence_actually_inspected"] if item.get("ok"))
    record=decode((target/"run_record.json").read_bytes())
    assert record["case_configuration"]["case_id"]==case_id
    assert record["evidence_nature"]=="synthetic"


def test_existing_afghanistan_bundle_still_uses_original_interface(cases):
    from src.workflow.scientific_case import CASE_IDS
    assert set(CASE_IDS)=={"afghanistan_2022","tohoku_2011"}
    # Existing regression fixtures and real accepted bundles are covered by the
    # unchanged original tests; the optional case does not change their layout.
    assert load_case("afghanistan_2022").event["magnitude"]==6.0


def test_shared_agent_cli_reads_case_bound_evidence(cases,tmp_path):
    from examples.run_scientific_case_agent import main
    source=cases["tohoku_2011"]
    e=evidence(source)
    count=e.call("get_temporal_summary","{}")["data"]["analysis"]["expected_observations"]
    final=_abstention("Controlled synthetic evidence requires original-data review.")
    final["observed_facts"]=[dict(result_id="R1",pointer="/data/analysis/expected_observations",value_json=canonical(count))]
    script=tmp_path/"calls.json"
    write_json(script,[[dict(name="get_temporal_summary",arguments="{}",call_id="temporal")],
                       [dict(name="submit_assessment",arguments=canonical(final),call_id="submit")]])
    target=tmp_path/"agent"
    main(["--case",str(source["root"]/"bundle"/"case_configuration.json"),
          "--case-bundle-binding",str(source["root"]/"bundle"/"manifest_binding.json"),
          "--mode","pre_spatial","--evidence-root",str(source["root"]),"--output-dir",str(target),"--fake-script",str(script)])
    record=decode((target/"scientific_assessment.json").read_bytes())
    assert record["case_id"]=="tohoku_2011" and record["status"]=="submitted_for_researcher_review"


def test_changed_case_source_invalidates_running_snapshot(cases,tmp_path):
    source=cases["tohoku_2011"]
    root=tmp_path/"evidence"
    shutil.copytree(source["root"],root)
    e=EvidenceTools(root,"pre_spatial",case_config=source["case"],case_bundle_binding=source["binding"])
    path=root/"bundle"/"temporal_evidence.json"
    path.write_bytes(path.read_bytes()+b" ")
    assert e.call("get_temporal_summary","{}")["error"]=="evidence_changed"


def test_shared_reassessment_records_case_lineage_without_injecting_prior_prose(cases,tmp_path):
    from src.agent.scientific_review_agent import FakeModel,run_agent
    e=evidence(cases["tohoku_2011"])
    prior=tmp_path/"prior.json"
    write_json(prior,dict(case_id="tohoku_2011",narrative="DO_NOT_INJECT_PRIOR_HYPOTHESIS"))
    def model(history,tools):
        assert "DO_NOT_INJECT_PRIOR_HYPOTHESIS" not in canonical(history)
        return [dict(name="submit_assessment",arguments=canonical(_abstention("Additional human review is required.")),call_id="finish")]
    run=run_agent(FakeModel(model),e,"Reassess approved saved evidence.",reassessment_of=prior)
    assert run["case_id"]=="tohoku_2011"
    assert run["reassessment_of"]["sha256"]==metadata(prior.read_bytes())["sha256"]
    prior.write_text(canonical(dict(case_id="afghanistan_2022")),encoding="utf-8")
    with pytest.raises(ValueError,match="different case"):
        run_agent(FakeModel(model),e,"Review.",reassessment_of=prior)
