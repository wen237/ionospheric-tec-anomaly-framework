"""Synthetic operational tests; no live API or scientific D execution."""
from copy import deepcopy
from datetime import datetime, timezone
import socket
from types import SimpleNamespace

import pytest

from examples.demonstrate_case_generalization import make_fixture_bundle
from examples import prepare_pre_spatial_evaluation as preparation
from src.agent.scientific_evidence_tools import EvidenceTools, compact, strict_json
from src.agent.scientific_review_agent import (
    FakeModel, _abstention, _check_assessment, run_agent,
)
from src.workflow.case_evidence_export import write_json
from src.workflow.space_weather_evidence import build_space_weather_report
from src.workflow.window_sensitivity import bounds


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    data = make_fixture_bundle("tohoku_2011", tmp_path_factory.mktemp("pre-evaluation") / "fixture")
    weather = build_space_weather_report([], data["case"].to_dict()["temporal"], case_id="tohoku_2011",
        provenance=dict(provider="NASA OMNIWeb", product="OMNI2 hourly", retrieval_performed=False))
    pin = write_json(data["root"] / "synthetic_weather.json", weather)
    data["weather"] = dict(space_weather=dict(artifact="synthetic_weather.json", **pin))
    return data


def tools(bundle):
    return EvidenceTools(bundle["root"], "pre_spatial", case_config=bundle["case"],
                         case_bundle_binding=bundle["binding"], reasoning_bindings=bundle["weather"])


def test_saved_statistical_cells_and_native_interval_alignment(bundle):
    evidence = tools(bundle)
    history = evidence.call("get_historical_context", "{}")
    assert history["ok"], history
    assert history["data"]["statistical_significance"] == bundle["historical"]["statistical_significance"]
    assert history["data"]["configuration"]["critical_z"] == 1.96
    assert "not saved" in history["data"]["statistical_result_scope"]
    result = evidence.call("inspect_anomaly_interval", compact(dict(
        start_utc="2011-02-20T03:00:00Z", end_utc="2011-02-20T11:00:00Z")))
    assert result["ok"], result
    data = result["data"]
    assert data["native_alignment"]["first_native_epoch_utc"] == "2011-02-20T04:00:00Z"
    assert data["native_alignment"]["last_native_epoch_utc"] == "2011-02-20T10:00:00Z"
    assert data["native_alignment"]["observation_count"] == len(data["observations"]) == 4
    assert data["native_alignment"]["elapsed_hours"] == 8
    assert data["native_alignment"]["inclusive_utc_hour_slots"] == 9
    assert data["counts"]["valid_normal"] == 4
    assert data["temporal_interpolation"] == "none"


def proposed_comparison(evidence):
    windows = [bounds(dict(start_utc="2011-02-20T00:00:00Z", end_utc="2011-02-20T23:00:00Z")),
               bounds(dict(start_utc="2011-02-21T00:00:00Z", end_utc="2011-02-22T23:00:00Z"))]
    results = {f"R{i+1}": evidence.call("inspect_anomaly_interval", compact({k: w[k] for k in ("start_utc", "end_utc")}))
               for i, w in enumerate(windows)}
    refs = [dict(result_id=r, pointer="/data/native_alignment/observation_count") for r in results]
    final = _abstention("Review the independently motivated periods before selecting a spatial investigation.")
    final["observed_facts"] = [dict(**ref, value_json=compact(results[ref["result_id"]]["data"]["native_alignment"]["observation_count"])) for ref in refs]
    final["recommendation"].update(action="propose_follow_up", evidence=refs)
    final["follow_up_experiments"] = [dict(
        scientific_question="Does the spatial pattern change between the inspected periods?",
        supporting_evidence=refs, reason_for_investigation="Compare persistence and environmental alternatives before selection.",
        experiment_type="spatial_window_comparison", proposed_experiment="Submit both complete windows for researcher review before any spatial calculation.",
        proposed_windows=windows, evaluation_criteria=["Compare polarity, exposure denominators and geomagnetic context."],
        scientific_limitations=["Temporal observations alone cannot establish a spatial pattern or physical mechanism."],
        human_approval_required=True, execution_eligible=False)]
    return final, results


def test_future_spatial_comparison_requires_no_saved_D_outcome(bundle):
    evidence = tools(bundle)
    final, results = proposed_comparison(evidence)
    checked, flags = _check_assessment(final, results, evidence, reasoning_enabled=True)
    assert not flags
    assert checked["recommendation"]["cluster_id"] is None
    assert not checked["follow_up_experiments"][0]["execution_eligible"]
    assert "spatial" not in evidence.status


def test_weather_minimum_timestamps_locate_disturbances_without_changing_source(bundle):
    records = [SimpleNamespace(timestamp=datetime(2011, 3, 10, i, tzinfo=timezone.utc),
        year=2011, doy=69, hour=i, values=dict(kp=2., kp_x10=20., dst=dst, f107=100.))
        for i, dst in enumerate((-88., -10., 51.))]
    report = build_space_weather_report(records, bundle["case"].to_dict()["temporal"],
        case_id="tohoku_2011", provenance=dict(provider="NASA OMNIWeb", product="OMNI2 hourly", retrieval_performed=False))
    path = bundle["root"] / "synthetic_minimum_weather.json"
    pin = write_json(path, report)
    before = path.read_bytes()
    evidence = EvidenceTools(bundle["root"], "pre_spatial", case_config=bundle["case"],
        case_bundle_binding=bundle["binding"], reasoning_bindings=dict(space_weather=dict(artifact=path.name, **pin)))
    result = evidence.call("get_space_weather_summary", "{}")
    assert result["ok"], result
    assert result["data"]["summary"]["dst"]["minimum_utc_hours"] == ["2011-03-10T00:00:00Z"]
    assert result["data"]["summary"]["dst"]["maximum_utc_hours"] == ["2011-03-10T02:00:00Z"]
    assert "minimum_utc_hours" not in report["summary"]["dst"]
    assert path.read_bytes() == before


@pytest.mark.parametrize("fault", ["uninspected", "missing_native", "uncited_window", "single_window"])
def test_spatial_proposal_cannot_substitute_uninspected_or_weather_only_windows(bundle, fault):
    evidence = tools(bundle)
    final, results = proposed_comparison(evidence)
    p = final["follow_up_experiments"][0]
    if fault == "uninspected":
        p["proposed_windows"][0] = bounds(dict(start_utc="2011-02-23T00:00:00Z", end_utc="2011-02-23T23:00:00Z"))
    elif fault == "missing_native":
        del results["R2"]["data"]["native_alignment"]
    elif fault == "uncited_window":
        p["supporting_evidence"] = p["supporting_evidence"][:1]
    else:
        p["proposed_windows"] = p["proposed_windows"][:1]
    with pytest.raises(ValueError):
        _check_assessment(final, results, evidence, reasoning_enabled=True)


def test_single_submission_budget_stops_without_automatic_correction(bundle):
    evidence = tools(bundle)
    bad = _abstention("Review the evidence.")
    bad["follow_up_experiments"] = []
    bad["observed_facts"] = [dict(result_id="R1", pointer="/data/counts/positive", value_json="999999")]
    script = [[dict(name="get_temporal_summary", arguments="{}", call_id="read")],
              [dict(name="submit_assessment", arguments=compact(bad), call_id="submit")]]
    result = run_agent(FakeModel(script), evidence, "Review.", reasoning_enabled=True, max_assessment_submissions=1)
    assert result["status"] == "rejected_assessment"
    assert len(result["trace"]) == 2
    assert result["budgets"]["assessment_submissions"] == 1
    error = result["trace"][-1]["calls"][0]["result"]["error"]
    assert error["resubmission_allowed"] is False and error["remaining_assessment_attempts"] == 0


@pytest.mark.parametrize("value", [0, 3, True])
def test_submission_budget_cannot_expand_or_bypass_the_bound(bundle, value):
    with pytest.raises(ValueError, match="submission budget"):
        run_agent(FakeModel([]), tools(bundle), "Review.", max_assessment_submissions=value)


def test_preparation_rejects_synthetic_science_and_invalid_bindings(bundle, tmp_path):
    case_path = str(bundle["root"] / "bundle" / "case_configuration.json")
    args = (case_path, bundle["root"], bundle["binding"], bundle["weather"])
    with pytest.raises(ValueError, match="synthetic"):
        preparation.prepare(*args, tmp_path / "synthetic_rejected", model="explicit-test-model")
    bad = deepcopy(bundle["binding"])
    bad["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="validated"):
        preparation.prepare(case_path, bundle["root"], bad, bundle["weather"], tmp_path / "invalid", model="explicit-test-model")
    assert not (tmp_path / "invalid").exists()


def test_preparation_is_offline_and_reserves_fresh_live_output(bundle, tmp_path, monkeypatch):
    evidence = tools(bundle)
    # Simulate the observed-snapshot contract for this operational unit test.
    # All numbers remain explicitly synthetic fixture values, never research evidence.
    evidence.case_bundle["evidence_nature"] = "observed_saved"
    monkeypatch.setattr(preparation, "EvidenceTools", lambda *a, **kw: evidence)
    def forbidden(*args, **kwargs):
        raise AssertionError("Preparation tried to create a model or use the network")
    from src.agent import scientific_review_agent
    monkeypatch.setattr(scientific_review_agent, "OpenAIModel", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    target = tmp_path / "prepared"
    result = preparation.prepare("tohoku_2011", bundle["root"], bundle["binding"], bundle["weather"], target, model="explicit-test-model")
    assert result["status"] == "prepared_awaiting_researcher_authorization"
    assert result["paid_call_performed"] is False
    assert result["limits"]["assessment_submissions"] == 1
    assert result["limits"]["transport_retries"] == 0
    assert not (target / "live_run_01").exists()
    command = strict_json((target / "live_command.json").read_bytes())["argv"]
    assert "--live" in command and command[command.index("--model") + 1] == "explicit-test-model"
    assert command[command.index("--max-assessment-submissions") + 1] == "1"
    assert len((target / "question.txt").read_bytes()) < 8000
    with pytest.raises((ValueError, FileExistsError)):
        preparation.prepare("tohoku_2011", bundle["root"], bundle["binding"], bundle["weather"], target, model="explicit-test-model")
