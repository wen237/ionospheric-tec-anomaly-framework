"""Pure-Python Replay UI tests; no Streamlit/OpenAI/Framework imports required."""

import json
from pathlib import Path

import pytest

from src.agent.replay_view import ReplayError, assessment_sections, load_replay, step_details


def dump(path: Path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")


def sample(tmp_path):
    root = tmp_path / "run_01"
    root.mkdir()
    dump(root / "agent_trace.json", [
        {"turn": 1, "phase": "evidence_collection", "calls": [{"name": "get_temporal_summary", "arguments": "{}"}], "result": {"ok": True, "data": {"counts": {"positive": 5}}, "sources": [{"artifact": "a.json"}]}},
        {"turn": 2, "phase": "assessment_draft", "calls": [{"name": "submit_assessment_draft", "arguments": '{"private":"draft payload"}'}]},
    ])
    dump(root / "run_record.json", {"status": "ready_for_human_review", "scientific_approval": False, "model": {"model": "fake-model", "live": False}, "assessment": {"recommendation": {"action": "abstain"}}})
    dump(root / "draft_00.validation.json", {"validated": True, "decision": "validated", "validation_issues": []})
    dump(tmp_path / "run_01.process_outcome.json", {"uninterrupted_workflow_verified": False, "process_exit_code": 0})
    return root


def test_valid_replay_and_draft_not_exposed(tmp_path):
    replay = load_replay(sample(tmp_path))
    assert replay.status == "ready_for_human_review"
    assert replay.live_label.startswith("Offline")
    assert replay.retrieved_tools == 1
    assert replay.draft_count == 1
    assert replay.declared_uninterrupted is False
    assert assessment_sections(replay)["recommendation"]["action"] == "abstain"
    assert step_details(replay.trace[0])["result_fields"] == ["counts"]
    assert "private" not in str(step_details(replay.trace[1]))


def test_missing_optional_files_still_replays(tmp_path):
    root = sample(tmp_path)
    (root / "run_record.json").unlink()
    (root / "draft_00.validation.json").unlink()
    (tmp_path / "run_01.process_outcome.json").unlink()
    replay = load_replay(root)
    assert replay.status == "unknown"
    assert replay.validation is None
    assert replay.declared_uninterrupted is None


def test_missing_trace_rejected(tmp_path):
    root = sample(tmp_path)
    (root / "agent_trace.json").unlink()
    with pytest.raises(ReplayError, match="Required file missing"):
        load_replay(root)


def test_bad_json_or_malformed_trace_rejected(tmp_path):
    root = sample(tmp_path)
    (root / "agent_trace.json").write_text("[broken", encoding="utf-8")
    with pytest.raises(ReplayError, match="Cannot read JSON"):
        load_replay(root)
    dump(root / "agent_trace.json", [{"turn": 1, "calls": [3]}])
    with pytest.raises(ReplayError, match="Malformed tool call"):
        load_replay(root)


def test_symlinked_file_rejected(tmp_path):
    root = sample(tmp_path)
    target = root / "trace_data.json"
    (root / "agent_trace.json").rename(target)
    try:
        (root / "agent_trace.json").symlink_to(target)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("Windows symlink creation privilege unavailable; rejection not exercised")
        raise
    with pytest.raises(ReplayError, match="regular file"):
        load_replay(root)


def test_size_limit_rejected(tmp_path, monkeypatch):
    import src.agent.replay_view as view

    root = sample(tmp_path)
    monkeypatch.setattr(view, "MAX_JSON_BYTES", 1)
    with pytest.raises(ReplayError, match="exceeds"):
        load_replay(root)


def test_built_in_synthetic_walkthrough():
    root = Path(__file__).resolve().parents[2] / "examples" / "gui_replay_synthetic"
    replay = load_replay(root)
    assert replay.record["evidence_nature"] == "synthetic_demo"
    assert replay.model_label.startswith("FakeModel")
    assert replay.retrieved_tools == 2
    assert replay.draft_count == 1
    assert replay.validation["validated"] is False
    assert replay.declared_uninterrupted is None
