"""Synthetic Run 02 citation/wording regressions; no scientific workflow or API."""
from copy import deepcopy
import socket
from types import SimpleNamespace

import pytest

from src.agent import scientific_review_agent as agent
from src.agent import scientific_evidence_tools as evidence_module
from src.agent.scientific_evidence_tools import EvidenceTools, citation_roots, compact


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Offline recovery test attempted a model/network call")
    monkeypatch.setattr(agent.OpenAIModel, "__init__", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)


def refs(result_id, pointer, count=1):
    return [dict(result_id=result_id, pointer=pointer) for _ in range(count)]


def fixture_submission():
    """Same 66 citation occurrences and 12 failed locations, synthetic values."""
    results = dict(
        R1=dict(ok=True, data=dict(analysis={}, counts=dict(positive=7, negative=3),
            quality=dict(finite_observed_rows=12), location=dict(grid_latitude=10.0, grid_longitude=20.0),
            daily_observations=[dict(positive=1, negative=2) for _ in range(16)])),
        R2=dict(ok=True, data=dict(value=1, reference_selection={}, original_observation_quality="unknown")),
        R8=dict(ok=True, data=dict(rows=[dict(values=dict(dst=-10.0, kp=3.0)) for _ in range(24)])))
    bad = ["/data/analysis/counts/positive", "/data/analysis/counts/negative",
        "/data/analysis/quality/finite_observed_rows", "/data/analysis/location/grid_latitude",
        "/data/analysis/location/grid_longitude"]
    values = [7, 3, 12, 10.0, 20.0]
    p = agent._abstention("Submit for researcher review only.")
    p["observed_facts"] = [dict(result_id="R1", pointer=pointer, value_json=compact(value)) for pointer,value in zip(bad,values)]
    p["observed_facts"] += [dict(result_id="R2", pointer="/data/value", value_json="1") for _ in range(19)]
    p["scientific_inferences"] = [dict(
        text="This supports a pre-earthquake TEC anomaly candidate for spatial verification, not a claim that all significant cells are pre-event clusters or a unique seismogenic cause.",
        evidence=refs("R1",bad[0])+refs("R1",bad[1])+refs("R1","/data/analysis/daily_observations/13/positive")
                 +refs("R1","/data/analysis/daily_observations/15/negative")+refs("R2","/data/value",4)),
        dict(text="Cluster 0 maps to 2011-02-22T13:00Z; cluster 1 maps to 2011-03-08T04:00Z. Neither anchor is a window boundary.", evidence=refs("R2","/data/value",11)),
        dict(text="Space-weather timing is descriptive context; no spatial result is available.", evidence=refs("R2","/data/value",6))]
    p["alternative_explanations"] = [dict(text="Natural variability remains a possible contributor.",
        evidence=refs("R8","/data/rows/14/values/dst")+refs("R8","/data/rows/15/values/kp")+refs("R8","/data/rows/rows")+refs("R2","/data/value")),
        dict(text="Historical source observation quality is unknown.",
            evidence=refs("R2","/data/quality/original_observation_quality")+refs("R2","/data/reference_selection/original_observation_quality"))]
    p["missing_evidence"] = ["Saved spatial evidence.", "Source observation quality.",
        "Independent-case or prospective validation and physical-mechanism evidence sufficient to distinguish seismic from geomagnetic or other causes."]
    p["recommendation"].update(action="propose_follow_up", evidence=refs("R2","/data/value",5))
    p["follow_up_experiments"] = [dict(scientific_question="How does local weather affect the interpretation?",
        supporting_evidence=refs("R2","/data/value",6), reason_for_investigation="Review alternatives before attributing the observations.",
        experiment_type="space_weather_control", proposed_experiment="Submit an environmental comparison for researcher review.",
        proposed_windows=[], evaluation_criteria=["Compare polarity.", "Compare environmental context.",
            "Review any EPZ radius and membership criterion before use; do not treat descriptive distances as validated EPZ results. Compare the candidate against a researcher-approved nearby extension or alternative period."],
        scientific_limitations=["No D or EPZ outcome is asserted."], human_approval_required=True, execution_eligible=False)]
    return p, results


def references(value, path=""):
    if type(value) is dict:
        if {"result_id", "pointer"} <= value.keys():
            yield path, value
        for key, child in value.items():
            yield from references(child, path+"/"+key)
    elif type(value) is list:
        for i, child in enumerate(value):
            yield from references(child, path+"/"+str(i))


def repair_pointers(p, results):
    corrected = deepcopy(p)
    edits = []
    for path, ref in references(corrected):
        try:
            agent._resolve(ref, results)
            continue
        except agent.AssessmentReferenceError:
            pass
        old = ref["pointer"]
        if ref["result_id"] == "R1":
            ref["pointer"] = old.replace("/data/analysis/", "/data/", 1)
        elif ref["result_id"] == "R2":
            ref["pointer"] = "/data/original_observation_quality"
        else:
            ref["pointer"] = "/data/rows"
        agent._resolve(ref, results)
        edits.append((path,old,ref["pointer"]))
    return corrected, edits


def tools():
    return SimpleNamespace(mode="pre_spatial", status={}, case_config=None, case_adapter=False)


def issues(p, results):
    with pytest.raises(agent.AssessmentValidationError) as raised:
        agent._check_assessment(p, results, tools(), reasoning_enabled=True)
    return raised.value


def test_exact_run02_pointer_occurrences_and_truncated_feedback():
    p, results = fixture_submission()
    original = deepcopy(p)
    all_refs = list(references(p))
    assert len(all_refs) == 66
    bad = []
    for location, ref in all_refs:
        try:
            agent._resolve(ref, results)
        except agent.AssessmentReferenceError:
            bad.append(location)
    assert bad == ["/observed_facts/"+str(i) for i in range(5)] + [
        "/scientific_inferences/0/evidence/"+str(i) for i in range(4)] + [
        "/alternative_explanations/0/evidence/2", "/alternative_explanations/1/evidence/0", "/alternative_explanations/1/evidence/1"]
    error = issues(p,results)
    assert error.truncated is True
    assert len(error.issues) == 12
    assert {i["code"] for i in error.issues} == {"invalid_evidence_reference"}
    assert p == original


def test_pointer_only_correction_retains_numeric_rule_after_narrow_wording_repairs():
    p, results = fixture_submission()
    before_results = deepcopy(results)
    corrected, edits = repair_pointers(p,results)
    assert len(edits) == 12
    assert len(list(references(corrected))) == 66
    for path, old, new in edits:
        obj = p
        for key in path.split("/")[1:]:
            obj = obj[int(key)] if type(obj) is list else obj[key]
        assert obj["pointer"] == old  # Original model submission is untouched.
    error = issues(corrected,results)
    assert error.truncated is False
    assert error.issues == [
        dict(code="unchecked_numerical_narrative",assessment_location="/scientific_inferences/1/text")]
    assert results == before_results
    assert corrected["follow_up_experiments"] == p["follow_up_experiments"]
    for key in ("scientific_inferences","alternative_explanations"):
        assert [r["text"] for r in corrected[key]] == [r["text"] for r in p[key]]
    assert [r["value_json"] for r in corrected["observed_facts"]] == [r["value_json"] for r in p["observed_facts"]]


def test_navigation_hints_do_not_relax_observed_values_or_unsupported_claims():
    p, results = fixture_submission()
    p, _ = repair_pointers(p,results)
    p["observed_facts"][0]["value_json"] = "999"
    assert "unsupported_observed_value" in {v["code"] for v in issues(p,results).issues}
    p["scientific_inferences"][0]["text"] = "Framework D passed."
    assert "unexecuted_spatial_verification_claim" in {v["code"] for v in issues(p,results).issues}


def successful_tool(data):
    # Exercise the real bounded serializer, without initializing inputs or a
    # scientific fixture. This is metadata-only behavior shared by all cases.
    e = object.__new__(EvidenceTools)
    e.mode, e.case_adapter, e.bundle, e.status = "pre_spatial", False, {}, {}
    e.recheck = lambda: None
    e._dispatch = lambda name,args: (data, [])
    return e.call("get_temporal_summary", "{}")


def test_literal_citation_roots_are_actual_paths_not_invented_hierarchy():
    data = dict(analysis={}, counts=dict(positive=7), quality=dict(finite_observed_rows=12),
        location=dict(grid_latitude=10.0), daily_observations=[dict(positive=1)],
        original_observation_quality="unknown", rows=[dict(values={})])
    before = deepcopy(data)
    result = successful_tool(data)
    assert result["ok"] and result["data"] == before
    for key in data:
        assert "/data/"+key in result["citation_roots"]["pointers"]
        assert agent._resolve(dict(result_id="R1",pointer="/data/"+key),{"R1":result}) == data[key]
    for bad in ("/data/analysis/counts/positive","/data/rows/rows","/citation_roots/pointers/0"):
        with pytest.raises(agent.AssessmentReferenceError):
            agent._resolve(dict(result_id="R1",pointer=bad),{"R1":result})
    assert data == before


def test_citation_roots_use_strict_pointer_escaping_and_keep_bounds():
    data = {"a/b~c": [7], **{str(i):i for i in range(40)}, "x"*300:None}
    hint = citation_roots(data)
    assert hint["truncated"] is True and len(hint["pointers"]) == evidence_module.MAX_CITATION_ROOTS
    escaped = citation_roots({"a/b~c":[7]})["pointers"][0]
    assert escaped == "/data/a~1b~0c"
    assert agent._resolve(dict(result_id="R1",pointer=escaped+"/0"),{"R1":dict(ok=True,data=data)}) == 7
    assert all(len(p.encode()) <= evidence_module.MAX_CITATION_ROOT_BYTES for p in hint["pointers"])


def test_navigation_metadata_is_inside_existing_response_budget(monkeypatch):
    data = dict(counts=dict(positive=7))
    bare_size = len(compact(dict(ok=True,data=data,sources=[])).encode())
    monkeypatch.setattr(evidence_module,"MAX_TOOL_BYTES",bare_size)
    assert successful_tool(data) == dict(ok=False,error="tool_output_limit")
    assert "citation_roots.pointers" in agent.SYSTEM
    assert (agent.MAX_TOOL_CALLS,agent.MAX_TURNS,agent.MAX_OUTPUT_TOKENS) == (8,10,6144)
