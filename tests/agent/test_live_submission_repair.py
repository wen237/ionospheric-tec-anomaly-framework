"""In-memory reproductions of Live 01 errors; no saved research inputs or APIs."""
from copy import deepcopy
from datetime import datetime, timedelta
import json
import re
import socket
from types import SimpleNamespace

import pytest

from src.agent import scientific_review_agent as agent
from src.agent.scientific_evidence_tools import compact


NEGATED_EPZ = "Do not infer EPZ membership, causal attribution or predictive skill from a spatial result alone."


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Offline validation attempted a network/model call")
    monkeypatch.setattr(agent.OpenAIModel, "__init__", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)


def context(case_id="synthetic_case", mode="pre_spatial", reviewed=False):
    case = SimpleNamespace(case_id=case_id, to_dict=lambda: dict(epz=dict(
        review_status="researcher_reviewed" if reviewed else "unreviewed")))
    status = dict(spatial="validated_snapshot", epz_diagnostic="validated_snapshot") if reviewed else {}
    return SimpleNamespace(mode=mode, case_config=case, case_adapter=True, status=status)


def native_interval(day, positive, negative):
    first = datetime(2011, 2, day)
    rows = [dict(timestamp_utc=(first + timedelta(hours=2*i)).isoformat() + "Z",
                 classification="positive" if i < positive else "negative" if i < positive + negative else "valid_normal",
                 anomaly_code=1 if i < positive else -1 if i < positive + negative else 0) for i in range(84)]
    window = dict(start_utc=rows[0]["timestamp_utc"], end_utc=(first+timedelta(hours=167)).isoformat()+"Z", inclusive_hours=168)
    return dict(ok=True, data=dict(window=window, observations=rows,
        counts=dict(positive=positive, negative=negative, valid_normal=84-positive-negative, unclassifiable=0),
        native_alignment=dict(observation_count=84, cadence_hours=2)))


def failed_submission():
    results = {
        "R2": dict(ok=True, data=dict(analysis={}, counts=dict(positive=3), daily_observations=[dict(positive=3)])),
        "R3": dict(ok=True, data=dict(reference_selection={}, original_observation_quality="unknown")),
        "R5": dict(ok=True, data=dict(resolution=dict(kp=dict(native_resolution_hours=3)))),
        "R7": native_interval(1, 4, 2), "R8": native_interval(9, 8, 0),
    }
    ref = dict(result_id="R2", pointer="/data/counts/positive")
    p = agent._abstention("Review the inspected periods.")
    p["observed_facts"] = [dict(**ref, value_json="3")]
    p["alternative_explanations"] = [dict(text="Natural variability requires review.", evidence=[ref]), dict(
        text="Historical observation quality is unknown.", evidence=[
            dict(result_id="R2", pointer="/data/analysis/daily_observations"),
            dict(result_id="R3", pointer="/data/reference_selection/original_observation_quality")])]
    p["scientific_inferences"] = [dict(text="Saved observations support descriptive review.", evidence=[ref]) for _ in range(2)]
    p["scientific_inferences"].append(dict(text="The saved daily/3-hour indices repeat in hourly exports.", evidence=[
        dict(result_id="R5", pointer="/data/resolution")]))
    p["recommendation"].update(action="propose_follow_up", evidence=[ref])
    p["follow_up_experiments"] = [dict(scientific_question="How do the inspected temporal regimes compare spatially?",
        supporting_evidence=[dict(result_id=r, pointer=pointer) for r in ("R7", "R8")
                             for pointer in ("/data/counts", "/data/native_alignment")],
        reason_for_investigation="Compare the independently inspected regimes before selection.",
        experiment_type="spatial_window_comparison", proposed_experiment="Submit both windows for future spatial review.",
        proposed_windows=[results[r]["data"]["window"] for r in ("R7", "R8")],
        evaluation_criteria=["Compare polarity.", "Compare environmental alternatives.", NEGATED_EPZ],
        scientific_limitations=["Temporal observations cannot establish spatial coherence."],
        human_approval_required=True, execution_eligible=False)]
    return p, results


def corrected_submission():
    p, results = failed_submission()
    p["alternative_explanations"][1]["evidence"][0]["pointer"] = "/data/daily_observations"
    p["alternative_explanations"][1]["evidence"][1]["pointer"] = "/data/original_observation_quality"
    p["scientific_inferences"][2]["text"] = "Documented native cadences differ from export cadence; repeated rows are not independent measurements."
    for r, key in (("R7", "negative"), ("R8", "positive")):
        ref = dict(result_id=r, pointer="/data/counts/"+key)
        p["observed_facts"].append(dict(**ref, value_json=compact(results[r]["data"]["counts"][key])))
        p["follow_up_experiments"][0]["supporting_evidence"].append(ref)
    return p, results


def codes(proposed, results, tools=None):
    with pytest.raises(agent.AssessmentValidationError) as raised:
        agent._check_assessment(proposed, results, tools or context(), reasoning_enabled=True)
    return {v["code"] for v in raised.value.issues}, raised.value.issues


def test_exact_failure_paths_remain_strict_except_confirmed_negation_false_positive():
    p, results = failed_submission()
    actual, issues = codes(p, results)
    assert actual == {"invalid_evidence_reference", "proposal_without_checked_observations", "unchecked_numerical_narrative"}
    assert [(i["code"], i["assessment_location"]) for i in issues] == [
        ("invalid_evidence_reference", "/alternative_explanations/1/evidence/0"),
        ("invalid_evidence_reference", "/alternative_explanations/1/evidence/1"),
        ("proposal_without_checked_observations", "/follow_up_experiments/0/supporting_evidence"),
        ("unchecked_numerical_narrative", "/scientific_inferences/2/text")]
    assert re.search(r"\bEPZ\s+membership\b", NEGATED_EPZ)  # The exact old false-positive rule.
    assert not agent._unreviewed_epz_claim(NEGATED_EPZ)


@pytest.mark.parametrize("case_id", ["afghanistan_2022", "tohoku_2011"])
def test_corrected_scalar_counts_pass_without_observation_row_citations(case_id):
    p, results = corrected_submission()
    checked, flags = agent._check_assessment(p, results, context(case_id), reasoning_enabled=True)
    assert not flags and checked["follow_up_experiments"][0]["execution_eligible"] is False
    assert not any("/observations/" in f["pointer"] for f in p["observed_facts"])
    assert len(results["R7"]["data"]["observations"]) == 84


def test_complete_equality_checked_parent_count_objects_also_satisfy_contract():
    p, results = corrected_submission()
    p["observed_facts"] = [dict(result_id="R7", pointer="/data/counts", value_json=compact(results["R7"]["data"]["counts"]))]
    assert agent._check_assessment(p, results, context(), reasoning_enabled=True)[1] == []


@pytest.mark.parametrize("fault", ["invalid_path", "wrong_scalar", "wrong_type", "parent_only", "uninspected", "unapproved_execution", "numeric"])
def test_repairs_cannot_relax_evidence_or_authority_checks(fault):
    p, results = corrected_submission()
    if fault == "invalid_path": p["observed_facts"][1]["pointer"] = "/data/counts/negatives"
    elif fault == "wrong_scalar": p["observed_facts"][1]["value_json"] = "99"
    elif fault == "wrong_type": p["observed_facts"][1]["value_json"] = '"2"'
    elif fault == "parent_only": p["follow_up_experiments"][0]["supporting_evidence"] = p["follow_up_experiments"][0]["supporting_evidence"][:4]
    elif fault == "uninspected": del results["R8"]
    elif fault == "unapproved_execution": p["follow_up_experiments"][0]["execution_eligible"] = True
    else: p["scientific_inferences"][2]["text"] = "The cadence is 3 hours."
    with pytest.raises(ValueError):
        agent._check_assessment(p, results, context(), reasoning_enabled=True)


@pytest.mark.parametrize("text", [NEGATED_EPZ, "EPZ membership remains unknown.", "Do not claim EPZ membership."])
def test_narrow_EPZ_limitations_pass(text):
    assert not agent._unreviewed_epz_claim(text)


@pytest.mark.parametrize("text", [
    "The grid is inside the EPZ.", "EPZ membership is confirmed.",
    "Do not infer EPZ membership; the grid is within the EPZ.",
    "Do not infer EPZ membership, but the EPZ contains the grid.",
    "Do not infer EPZ membership, and the EPZ contains the grid.",
    "Do not infer EPZ membership and the EPZ contains the grid.",
    "Do not only infer EPZ membership.", "It is not true that we do not infer EPZ membership.",
    "EPZ membership is unknown, but the EPZ covers the observations.",
])
def test_negation_cannot_exempt_later_positive_or_ambiguous_EPZ_assertions(text):
    assert agent._unreviewed_epz_claim(text)


@pytest.mark.parametrize("text,allowed", [(NEGATED_EPZ, True), ("The grid is inside the EPZ.", False)])
def test_legacy_interface_has_the_same_EPZ_availability_boundary(text, allowed):
    p, results = corrected_submission()
    p["follow_up_experiments"][0]["evaluation_criteria"][2] = text
    legacy = SimpleNamespace(mode="pre_spatial", status={}, case_config=None, case_adapter=False)
    if allowed:
        assert agent._check_assessment(p, results, legacy, reasoning_enabled=True)[1] == []
    else:
        checked,flags=agent._check_assessment(p,results,legacy,reasoning_enabled=True)
        assert not flags and checked['scientific_review_issues'][0]['code']=='unreviewed_epz_interpretation'


@pytest.mark.parametrize("text", [
    "The evidence supports a statistically supported pre-earthquake TEC anomaly candidate warranting spatial verification.",
    "The evidence confirms a potential seismic precursor signature.",
    "The evidence confirms a possible seismo-ionospheric association.",
    "Possible interactions between geomagnetic disturbances and earthquake-related ionospheric processes warrant investigation.",
])
def test_framework_grounded_pre_spatial_interpretations_need_no_physical_proof(text):
    p, results = corrected_submission()
    p["scientific_inferences"][0]["text"] = text
    assert agent._check_assessment(p, results, context(), reasoning_enabled=True)[1] == []


@pytest.mark.parametrize("text", [
    "This proves a unique physical causal mechanism.", "The anomaly is a precursor.",
    "This pattern predicts earthquakes.", "Framework D has passed.",
    "Spatial verification has been completed.",
    "A PEIA has been identified according to the published framework.",
])
def test_supported_terms_do_not_exempt_unsupported_strong_claims(text):
    p, results = corrected_submission()
    p["scientific_inferences"][0]["text"] = text
    if text in ('Framework D has passed.','Spatial verification has been completed.'):
        assert 'unexecuted_spatial_verification_claim' in codes(p,results)[0]
    else:
        checked,flags=agent._check_assessment(p,results,context(),reasoning_enabled=True)
        assert not flags and checked['scientific_inferences'][0]['text']==text
        assert checked['scientific_review_issues']


def identified_submission():
    # Hand-authored schema examples, not a new scientific criterion or computed D.
    results = {
        "A": dict(ok=True, data=dict(analysis={}, counts=dict(positive=3))),
        "BC": dict(ok=True, data=dict(population_baseline={}, anchors=[], significant_cells=2)),
        "D": dict(ok=True, data=dict(experiment="A", peaks={}, published_check=dict(criteria_satisfied=True))),
        "EPZ": dict(ok=True, data=dict(record_type="case_epz_diagnostic", experiments={}, physical_influence_boundary_validated=False)),
    }
    refs = [dict(result_id=r, pointer=ptr) for r, ptr in (
        ("A", "/data/counts/positive"), ("BC", "/data/significant_cells"),
        ("D", "/data/published_check/criteria_satisfied"), ("EPZ", "/data/physical_influence_boundary_validated"))]
    p = agent._abstention("Scientific review is required.")
    p["observed_facts"] = [dict(**r, value_json=compact(agent._resolve(r, results))) for r in refs]
    p["scientific_inferences"] = [dict(text="A PEIA has been identified according to the published framework.", evidence=refs)]
    p["recommendation"].update(action="review_spatial_comparison", evidence=refs)
    return p, results


@pytest.mark.parametrize("case_id", ["afghanistan_2022", "tohoku_2011"])
@pytest.mark.parametrize("text", [
    "A PEIA has been identified according to the published framework.",
    "The evidence confirms that a pre-earthquake ionospheric anomaly (PEIA) has been identified under the published methodology.",
])
def test_operational_post_spatial_identification_is_distinct_from_unique_physics(case_id, text):
    p, results = identified_submission()
    p["scientific_inferences"][0]["text"] = text
    checked, flags = agent._check_assessment(p, results, context(case_id, "post_spatial", True))
    assert flags == []
    assert checked["observed_facts"][-1]["value"] is False  # No independent physical-boundary proof required.


@pytest.mark.parametrize("text", ["Published framework criteria are satisfied.", "Framework D has passed."])
def test_false_cited_framework_checks_cannot_be_claimed_satisfied(text):
    p, results = identified_submission()
    p["scientific_inferences"][0]["text"] = text
    results["D"]["data"]["published_check"]["criteria_satisfied"] = False
    p["observed_facts"][2]["value_json"] = "false"
    with pytest.raises(agent.AssessmentValidationError) as raised:
        agent._check_assessment(p, results, context(mode="post_spatial", reviewed=True))
    assert {i["code"] for i in raised.value.issues} == {"framework_claim_contradicts_cited_check"}


@pytest.mark.parametrize("text", ["Do not claim Framework D has passed.", "Do not claim published framework criteria are satisfied."])
def test_negative_framework_limitations_do_not_assert_false_checks(text):
    p, results = identified_submission()
    p["scientific_inferences"][0]["text"] = text
    results["D"]["data"]["published_check"]["criteria_satisfied"] = False
    p["observed_facts"][2]["value_json"] = "false"
    assert agent._check_assessment(p, results, context(mode="post_spatial", reviewed=True))[1] == []


@pytest.mark.parametrize("fault", ["no_D", "no_EPZ", "uninspected_BC", "false_check", "no_method_scope"])
def test_operational_identification_requires_available_cited_consistent_framework_support(fault):
    p, results = identified_submission()
    tools = context(mode="post_spatial", reviewed=True)
    if fault == "no_D": tools.status["spatial"] = "unavailable_or_invalid"
    elif fault == "no_EPZ": tools.status["epz_diagnostic"] = "unavailable_or_invalid"
    elif fault == "uninspected_BC": p["scientific_inferences"][0]["evidence"] = [r for r in p["scientific_inferences"][0]["evidence"] if r["result_id"] != "BC"]
    elif fault == "false_check":
        results["D"]["data"]["published_check"]["criteria_satisfied"] = False
        p["observed_facts"][2]["value_json"] = "false"
    else: p["scientific_inferences"][0]["text"] = "A PEIA has been identified."
    if fault=='false_check':
        with pytest.raises(agent.AssessmentValidationError) as raised:agent._check_assessment(p,results,tools)
        assert raised.value.issues[0]['code']=='framework_claim_contradicts_cited_check'
    else:
        checked,flags=agent._check_assessment(p,results,tools)
        assert not flags and checked['scientific_review_issues']


def test_saved_submission_reviewer_uses_exact_original_results_and_preserves_files(tmp_path):
    from examples.review_saved_agent_submission import inspect_submission
    from src.workflow.space_weather_evidence import metadata
    run = tmp_path / "preserved_run"
    run.mkdir()
    results = dict(R1=dict(ok=True, data=dict(counts=dict(positive=3))))
    p = agent._abstention("Review the observed evidence.")
    p["observed_facts"] = [dict(result_id="R1", pointer="/data/counts/positive", value_json="4")]
    trace = [dict(turn=1, calls=[dict(name="get_temporal_summary", result_id="R1", result=results["R1"])]),
             dict(turn=2, calls=[dict(name="submit_assessment", arguments=compact(p))])]
    values = {"agent_request.json": compact(dict(mode="pre_spatial")), "agent_trace.json": compact(trace),
              "scientific_assessment.json": "{}", "scientific_assessment.md": "Preserved synthetic test run."}
    for name, value in values.items(): (run / name).write_text(value, encoding="utf-8")
    record = dict(availability={}, artifacts={name: metadata((run/name).read_bytes()) for name in values})
    (run / "run_record.json").write_text(compact(record), encoding="utf-8")
    before = {path.name: path.read_bytes() for path in run.iterdir()}
    review = inspect_submission(run)
    assert review["issues"][0]["code"] == "unsupported_observed_value"
    p["observed_facts"][0]["value_json"] = "3"
    assert inspect_submission(run, p)["accepted_by_current_validator"]
    assert all(path.read_bytes() == before[path.name] for path in run.iterdir())
    assert review["model_called"] is False and review["scientific_approval"] is False
