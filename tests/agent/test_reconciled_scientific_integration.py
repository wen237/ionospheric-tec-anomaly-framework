"""Synthetic shared-interface regressions: no live model or real Framework D."""
from copy import deepcopy
import socket

import pytest

from examples.demonstrate_case_generalization import make_fixture_bundle
from src.agent.scientific_evidence_tools import EvidenceTools, compact, MAX_TOOL_BYTES
from src.agent.scientific_review_agent import _abstention, _check_assessment, AssessmentValidationError
from src.agent.temporal_window_pages import complete_parents
from src.workflow.scientific_case import canonical, decode
from src.workflow.case_evidence_export import save_case_evidence
from src.workflow.window_planning import preview_anchor_based_daily_windows


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Offline test attempted network access")
    monkeypatch.setattr(socket, "create_connection", forbidden)
    monkeypatch.setattr(socket.socket, "connect", forbidden)


@pytest.fixture(scope="module")
def evidence(tmp_path_factory):
    data = make_fixture_bundle("tohoku_2011", tmp_path_factory.mktemp("reconciled") / "fixture")
    old = EvidenceTools(data["root"], "pre_spatial", case_config=data["case"], case_bundle_binding=data["binding"])
    raw = decode((data["root"] / old.case_bundle["artifacts"]["historical"]["artifact"]).read_bytes())
    event = dict(case_id=old.case_config.case_id, **{k: old.case_config.event[k] for k in ("event_id", "time_utc", "source_reference")})
    d = old.case_config.to_dict()
    d["candidate_windows"]["selected_cluster_ids"] = []
    from src.workflow.scientific_case import ScientificCase
    from src.workflow.window_planning import plan_anchor_based_daily_windows
    case = ScientificCase.from_dict(d)
    candidates = plan_anchor_based_daily_windows(old.temporal, raw, case_event=event, selected_cluster_ids=[], mode="retrospective")
    previews = preview_anchor_based_daily_windows(old.temporal, raw, case_event=event)
    binding = save_case_evidence(case, data["root"], data["root"] / "with_previews",
        temporal=old.temporal, historical=raw, candidates=candidates, previews=previews, evidence_nature="synthetic")
    return EvidenceTools(data["root"], "pre_spatial", case_config=case, case_bundle_binding=binding)


def pages(evidence):
    args = dict(start_utc="2011-03-01T00:00:00Z", end_utc="2011-03-10T23:00:00Z")
    return {"R" + str(i + 1): evidence.call("inspect_temporal_window_page", compact(dict(args, page_index=i))) for i in range(2)}


def submission(evidence):
    results = pages(evidence)
    results["R3"] = evidence.call("list_candidate_windows", "{}")
    p = _abstention("Inspect the complete parent before future spatial review.")
    refs = [dict(result_id=rid, pointer="/data/parent/counts/positive") for rid in ("R1", "R2")]
    p["observed_facts"] = [dict(ref, value_json=compact(results[ref["result_id"]]["data"]["parent"]["counts"]["positive"])) for ref in refs]
    p["recommendation"].update(action="propose_follow_up", evidence=refs)
    p["follow_up_experiments"] = [dict(scientific_question="Does this complete temporal interval warrant spatial investigation?",
        supporting_evidence=refs, reason_for_investigation="Compare the saved observations with the candidate context before selection.",
        experiment_type="spatial_window_investigation", proposed_experiment="Submit the complete inspected parent for researcher review.",
        proposed_windows=[results["R1"]["data"]["parent"]["window"]], evaluation_criteria=["Compare spatial polarity and local weather alternatives."],
        scientific_limitations=["No spatial result or physical attribution has been established."],
        human_approval_required=True, execution_eligible=False)]
    return p, results


def codes(proposed, results, evidence):
    with pytest.raises(AssessmentValidationError) as error:
        _check_assessment(proposed, results, evidence, reasoning_enabled=True)
    return {issue["code"] for issue in error.value.issues}


def test_preview_does_not_select_or_authorize(evidence):
    preview = evidence.previews
    assert evidence.case_config.to_dict()["candidate_windows"]["selected_cluster_ids"] == []
    assert preview["researcher_selected_cluster_ids"] == []
    assert preview["execution_eligible"] is False
    assert all(r["selected"] is False and r["preview_evaluated"] for r in preview["anchor_reports"])
    tool = evidence.call("list_candidate_windows", "{}")
    assert tool["ok"]
    assert set(tool["data"]["scientific_evidence_roles"]) == {
        "published_reference", "rule_based_candidate", "agent_exploratory_proposal", "researcher_approved_selection"}
    assert any("candidate_previews.json" in s["artifact"] for s in tool["sources"])


def test_complete_parent_native_pages_and_counts(evidence):
    results = pages(evidence)
    assert all(r["ok"] for r in results.values())
    assert all(len(compact(r).encode()) <= MAX_TOOL_BYTES for r in results.values())
    assert [len(r["data"]["observations"]) for r in results.values()] == [84, 36]
    assert len(complete_parents(results, evidence)) == 1
    parent = results["R1"]["data"]["parent"]
    assert parent["window"]["inclusive_hours"] == 240
    assert parent["native_alignment"]["observation_count"] == 120
    assert parent["temporal_interpolation"] == "none"
    assert parent["saved_observation_count"] == 120
    assert len(parent["daily_observations"]) == 10
    assert sum(parent["counts"].values()) == 120
    assert all(d["date_utc"].startswith("2011-03-") for d in parent["daily_observations"])


def test_valid_parent_proposal_keeps_roles_and_approval(evidence):
    p, results = submission(evidence)
    checked, flags = _check_assessment(p, results, evidence, reasoning_enabled=True)
    assert flags == []
    proposal = checked["follow_up_experiments"][0]
    assert proposal["evidence_role"] == "agent_exploratory_proposal"
    assert proposal["window_relationships"][0]["matches_published_reference"]
    assert proposal["window_relationships"][0]["researcher_approved"] is False
    assert proposal["window_relationships"][0]["execution_authorized"] is False


@pytest.mark.parametrize("damage", ["missing_page", "duplicate_page", "gap", "duplicate_epoch", "source", "case", "counts", "parent_boundaries"])
def test_incomplete_or_tampered_union_cannot_support_parent(evidence, damage):
    p, results = submission(evidence)
    if damage == "missing_page":
        del results["R2"]
        p["observed_facts"] = p["observed_facts"][:1]
        p["recommendation"]["evidence"] = p["recommendation"]["evidence"][:1]
        p["follow_up_experiments"][0]["supporting_evidence"] = p["follow_up_experiments"][0]["supporting_evidence"][:1]
    elif damage == "duplicate_page":
        results["R4"] = deepcopy(results["R1"])
    elif damage == "gap":
        results["R2"]["data"]["observations"].pop()
    elif damage == "duplicate_epoch":
        results["R2"]["data"]["observations"][0] = deepcopy(results["R1"]["data"]["observations"][-1])
    elif damage == "source":
        results["R2"]["data"]["parent"]["source"]["sha256"] = "0" * 64
    elif damage == "case":
        results["R2"]["data"]["parent"]["case_id"] = "another_case"
    elif damage == "counts":
        results["R2"]["data"]["parent"]["counts"]["negative"] += 1
    elif damage == "parent_boundaries":
        results["R2"]["data"]["parent"]["window"]["end_utc"] = "2011-03-09T23:00:00Z"
    assert complete_parents(results, evidence) == {}
    assert "proposal_window_not_inspected" in codes(p, results, evidence)


def test_parent_requires_all_page_citations_and_prior_preview(evidence):
    p, results = submission(evidence)
    p["follow_up_experiments"][0]["supporting_evidence"] = p["follow_up_experiments"][0]["supporting_evidence"][:1]
    assert "parent_proposal_requires_all_page_citations" in codes(p, results, evidence)
    p, results = submission(evidence)
    del results["R3"]
    assert "candidate_previews_not_inspected" in codes(p, results, evidence)


def test_parent_exact_values_and_pointers_remain_strict(evidence):
    p, results = submission(evidence)
    p["observed_facts"][0]["value_json"] = "12345"
    assert "unsupported_observed_value" in codes(p, results, evidence)
    p, results = submission(evidence)
    p["observed_facts"][0]["pointer"] = "/data/analysis/parent/counts/positive"
    assert "invalid_evidence_reference" in codes(p, results, evidence)


@pytest.mark.parametrize("args", [dict(start_utc="2011-03-01T00:00:00Z", end_utc="2011-03-10T23:00:00Z", page_index=True),
    dict(start_utc="2011-03-01T00:00:00Z", end_utc="2011-03-10T23:00:00Z", page_index=2),
    dict(start_utc="2011-03-01T00:00:00Z", end_utc="2011-03-11T23:00:00Z", page_index=0)])
def test_page_arguments_and_coverage_stay_bounded(evidence, args):
    assert evidence.call("inspect_temporal_window_page", compact(args))["ok"] is False
