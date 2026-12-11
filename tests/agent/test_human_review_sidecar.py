"""Offline Human Review sidecar tests (no Streamlit, LLM, framework or network)."""

import json
from pathlib import Path

import pytest

from src.agent.human_review_sidecar import (
    ALLOWED_DISPOSITIONS, CHECKS, EVIDENCE_DIMENSIONS, EVIDENCE_STATUSES, NOTE_FIELDS,
    LEGACY_SCHEMA_VERSION, ReviewError, prepare_review, read_review_json,
    serialize_review_json, serialize_review_markdown, source_identity,
)
from src.agent.replay_view import load_replay


FIXED_DATE = "2026-12-11T07:00:00+00:00"
FIXED_ID = "0" * 32


def dump(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def sample(tmp_path, synthetic=False):
    directory = tmp_path / "run_01"
    directory.mkdir()
    dump(directory / "agent_trace.json", [
        {"turn": 1, "phase": "evidence_collection", "calls": [{"name": "get_temporal_summary", "arguments": "{}"}], "result": {"ok": True, "data": {"counts": {"positive": 3}}}},
        {"turn": 2, "phase": "assessment_draft", "calls": [{"name": "submit_assessment_draft", "arguments": json.dumps({"secret": "should_not_export"})}]},
    ])
    dump(directory / "run_record.json", {"status": "ready_for_human_review", "scientific_approval": False, "execution_eligible": False, "model": {"model": "mock-api", "live": True}, "case_id": "tohoku_2011", **({"evidence_nature": "synthetic_demo"} if synthetic else {})})
    dump(directory / "scientific_assessment.json", {"assessment": {"scientific_inferences": []}})
    dump(directory / "draft_00.validation.json", {"validated": True, "validation_issues": []})
    dump(tmp_path / "run_01.process_outcome.json", {"uninterrupted_workflow_verified": True})
    return load_replay(directory)


def inputs(disposition="needs_additional_evidence"):
    return {
        "reviewer": "Researcher X",
        "disposition": disposition,
        "scientific_evidence_evaluation": dict.fromkeys(EVIDENCE_DIMENSIONS, "not_reviewed"),
        "acceptance_criteria": "Researcher-defined test criterion",
        "supporting_citations": "R1:example",
        "supporting_evidence": "R1 count inspected",
        "contradictory_evidence_and_alternative_explanations": "Solar weather unresolved",
        "decision_rationale": "Attribution cannot be concluded.",
        "recommended_next_steps": "Review other sources manually",
        "supporting_fact_ids": "R1:example",
    }


def create(run, values=None, identity=None):
    return prepare_review(run, values or inputs(), loaded_identity=identity or source_identity(run), created_at=FIXED_DATE, review_id=FIXED_ID)


def test_export_is_separate_and_never_changes_source(tmp_path):
    run = sample(tmp_path)
    before = source_identity(run)
    record = create(run)
    after = source_identity(run)
    assert before == after
    assert record["record_kind"] == "independent_human_review_sidecar"
    assert record["source"]["replay_fingerprint_sha256"] == before["replay_fingerprint_sha256"]
    assert record["authority"] == {
        "updates_scientific_approval": False,
        "authorizes_framework_execution": False,
        "reruns_scientific_validation": False,
        "can_override_agent_output": False,
    }
    assert record["source"]["recorded_agent_outcome"]["scientific_approval"] is False
    assert not any(x.name.startswith("human_review") for x in run.directory.iterdir())


def test_export_json_markdown_do_not_copy_raw_model_payload_or_paths(tmp_path):
    run = sample(tmp_path)
    record = create(run)
    exported = serialize_review_json(record)
    markdown = serialize_review_markdown(record)
    assert json.loads(exported)["researcher_review"]["reviewer"] == "Researcher X"
    assert b"scientific_agent_human_review_v2" in exported
    assert b"Independent Scientific AI Agent Human Review" in markdown
    for content in (exported, markdown):
        assert b"should_not_export" not in content
        assert str(tmp_path).encode() not in content
        assert b"Review" in content or b"review" in content


def test_export_refuses_changed_trace_after_initial_load(tmp_path):
    run = sample(tmp_path)
    identity = source_identity(run)
    (run.directory / "agent_trace.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ReviewError, match="changed since loading"):
        create(run, identity=identity)


def test_export_refuses_changed_outcome(tmp_path):
    run = sample(tmp_path)
    identity = source_identity(run)
    (tmp_path / "run_01.process_outcome.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ReviewError, match="changed since loading"):
        create(run, identity=identity)


def test_review_requires_author_and_rationale(tmp_path):
    run = sample(tmp_path)
    review = inputs()
    review["reviewer"] = " "
    with pytest.raises(ReviewError, match="Reviewer is required"):
        create(run, review)
    review = inputs()
    review["decision_rationale"] = " "
    with pytest.raises(ReviewError, match="Decision rationale is required"):
        create(run, review)


def test_no_unsupported_disposition_or_invalid_evaluation(tmp_path):
    run = sample(tmp_path)
    review = inputs("scientific_approval=true")
    with pytest.raises(ReviewError, match="Unknown"):
        create(run, review)
    review = inputs()
    review["scientific_evidence_evaluation"]["unknown_dimension"] = "supported"
    with pytest.raises(ReviewError, match="dimensions"):
        create(run, review)


def test_synthetic_is_training_only(tmp_path):
    run = sample(tmp_path, synthetic=True)
    with pytest.raises(ReviewError, match="Synthetic"):
        create(run, inputs("potentially_supported_with_limitations"))
    record = create(run, inputs("training_only"))
    assert record["synthetic_training_only"] is True
    assert record["researcher_review"]["disposition"] == "training_only"


def test_real_run_cannot_be_training_only(tmp_path):
    run = sample(tmp_path)
    with pytest.raises(ReviewError, match="reserved"):
        create(run, inputs("training_only"))
    for option in ALLOWED_DISPOSITIONS:
        if option != "training_only":
            assert create(run, inputs(option))["researcher_review"]["disposition"] == option


def test_source_file_symlink_not_allowed_where_supported(tmp_path):
    run = sample(tmp_path)
    old = run.directory / "draft_00.validation.json"
    target = run.directory / "original_validation.json"
    old.rename(target)
    try:
        old.symlink_to(target)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("Windows does not permit creating symlinks in this environment")
        raise
    with pytest.raises(ReviewError, match="Symlinked"):
        source_identity(run)


def test_invalid_timestamps_ids_and_too_long_notes(tmp_path):
    run = sample(tmp_path)
    with pytest.raises(ReviewError, match="UTC"):
        prepare_review(run, inputs(), loaded_identity=source_identity(run), created_at="localtime", review_id=FIXED_ID)
    with pytest.raises(ReviewError, match="identifier"):
        prepare_review(run, inputs(), loaded_identity=source_identity(run), created_at=FIXED_DATE, review_id="not-uuid")
    review = inputs()
    review["recommended_next_steps"] = "x" * 4001
    with pytest.raises(ReviewError, match="too long"):
        create(run, review)


def test_no_identity_cannot_export(tmp_path):
    run = sample(tmp_path)
    with pytest.raises(ReviewError, match="No loaded run identity"):
        prepare_review(run, inputs(), loaded_identity=None, created_at=FIXED_DATE, review_id=FIXED_ID)


def test_review_markdown_requires_schema(tmp_path):
    with pytest.raises(ReviewError, match="Unknown"):
        serialize_review_markdown({"schema_version": "other"})
    with pytest.raises(ReviewError, match="Unknown"):
        serialize_review_json({"schema_version": "other"})


@pytest.mark.parametrize("dimension", EVIDENCE_DIMENSIONS)
@pytest.mark.parametrize("status", EVIDENCE_STATUSES)
def test_each_dimension_status_persists_independently(tmp_path, dimension, status):
    run = sample(tmp_path)
    values = inputs("undetermined")
    values["scientific_evidence_evaluation"][dimension] = status
    record = create(run, values)
    saved = read_review_json(serialize_review_json(record))
    assert saved == record
    expected = dict.fromkeys(EVIDENCE_DIMENSIONS, "not_reviewed")
    expected[dimension] = status
    assert saved["researcher_review"]["scientific_evidence_evaluation"] == expected
    assert f"{dimension}: `{status}`" in serialize_review_markdown(record).decode()
    assert saved["researcher_review"]["disposition"] == "undetermined"


def test_missing_evaluations_are_not_judgments(tmp_path):
    run = sample(tmp_path)
    values = inputs()
    values.pop("scientific_evidence_evaluation")
    assert set(create(run, values)["researcher_review"]["scientific_evidence_evaluation"].values()) == {"not_reviewed"}
    values["scientific_evidence_evaluation"] = {"temporal_evidence": "insufficient_evidence", "statistical_evidence": "contradictory_evidence"}
    result = create(run, values)["researcher_review"]["scientific_evidence_evaluation"]
    assert result["temporal_evidence"] == "insufficient_evidence"
    assert result["statistical_evidence"] == "contradictory_evidence"
    assert result["spatial_evidence"] == "not_reviewed"


@pytest.mark.parametrize("bad", [None, True, "", "approved", 1, [], {}])
def test_invalid_evidence_status_rejected(tmp_path, bad):
    run = sample(tmp_path)
    values = inputs()
    values["scientific_evidence_evaluation"]["temporal_evidence"] = bad
    with pytest.raises(ReviewError, match="status"):
        create(run, values)


def test_pre_spatial_unavailable_is_explicit_not_inferred(tmp_path):
    run = sample(tmp_path)
    values = inputs()
    values["scientific_evidence_evaluation"]["spatial_evidence"] = "not_applicable"
    values["scientific_limitations"] = "Pre-Spatial Review: no D results available."
    human = create(run, values)["researcher_review"]
    assert human["scientific_evidence_evaluation"]["spatial_evidence"] == "not_applicable"
    assert human["notes"]["scientific_limitations"] == values["scientific_limitations"]


@pytest.mark.parametrize("status", ["supported", "contradictory_evidence"])
@pytest.mark.parametrize("disposition", ALLOWED_DISPOSITIONS[:-1])
def test_disposition_and_authority_do_not_derive_from_ratings(tmp_path, status, disposition):
    run = sample(tmp_path)
    before = {p.name: p.read_bytes() for p in run.directory.iterdir()}
    original_assessment = json.dumps(run.assessment, sort_keys=True)
    values = inputs(disposition)
    values["scientific_evidence_evaluation"] = dict.fromkeys(EVIDENCE_DIMENSIONS, status)
    record = create(run, values)
    serialize_review_json(record)
    serialize_review_markdown(record)
    assert record["researcher_review"]["disposition"] == disposition
    assert not any(record["authority"].values())
    assert record["source"]["recorded_agent_outcome"]["execution_eligible"] is False
    assert record["source"]["recorded_agent_outcome"]["scientific_approval"] is False
    assert {p.name: p.read_bytes() for p in run.directory.iterdir()} == before
    assert json.dumps(run.assessment, sort_keys=True) == original_assessment


@pytest.mark.parametrize("field", ["acceptance_criteria", "supporting_citations"])
def test_explicit_acceptance_requires_criteria_and_citations(tmp_path, field):
    run = sample(tmp_path)
    values = inputs("supported_under_explicit_researcher_criteria")
    values[field] = " "
    with pytest.raises(ReviewError, match="criteria and supporting citations are required"):
        create(run, values)


def test_four_independent_notes_exported_in_json_and_markdown(tmp_path):
    run = sample(tmp_path)
    values = inputs()
    for key in NOTE_FIELDS:
        values[key] = f"Human {key}: actual researcher reference R1:example, value 3; UTC window noted."
    record = create(run, values)
    assert json.loads(serialize_review_json(record))["researcher_review"]["notes"] == {key: values[key] for key in NOTE_FIELDS}
    markdown = serialize_review_markdown(record).decode()
    for key in NOTE_FIELDS:
        assert values[key] in markdown
    assert "Final Scientific Disposition" in markdown
    assert "Scientific Evidence Evaluation" in markdown


def test_legacy_read_only_round_trip_never_fabricates_ratings(tmp_path):
    run = sample(tmp_path)
    legacy = create(run)
    legacy["schema_version"] = LEGACY_SCHEMA_VERSION
    human = legacy["researcher_review"]
    human.pop("scientific_evidence_evaluation")
    for key in ("decision_rationale", "acceptance_criteria", "supporting_citations"):
        human.pop(key)
    human["checklist"] = {key: i % 2 == 0 for i, key in enumerate(CHECKS)}
    human["notes"] = {
        "fact_and_evidence_notes": "Original evidence note",
        "alternatives_and_limitations": "Original combined note",
        "decision_rationale": "Original rationale",
        "recommended_follow_up": "Original next steps",
        "supporting_fact_ids": "Original reference",
    }
    data = serialize_review_json(legacy)
    loaded = read_review_json(data)
    assert loaded == legacy
    assert serialize_review_json(loaded) == data
    assert "scientific_evidence_evaluation" not in loaded["researcher_review"]
    markdown = serialize_review_markdown(loaded).decode()
    assert "No scientific evidence ratings were recorded or inferred" in markdown
    for value in human["notes"].values():
        assert value in markdown


@pytest.mark.parametrize("data", [b"[]", b"{bad", b'{"schema_version":"unknown"}', b'{"schema_version":"scientific_agent_human_review_v1"}'])
def test_malformed_saved_review_rejected(data):
    with pytest.raises(ReviewError):
        read_review_json(data)
