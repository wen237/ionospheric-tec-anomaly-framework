"""Offline Streamlit form checks; optional GUI dependency, no scientific runs."""

from pathlib import Path

import pytest

pytest.importorskip("streamlit.testing.v1")
from streamlit.testing.v1 import AppTest

from src.agent.human_review_sidecar import EVIDENCE_DIMENSIONS, source_identity
from tests.agent.test_human_review_sidecar import sample


APP = Path(__file__).resolve().parents[2] / "apps" / "scientific_agent_replay.py"


def element(items, label):
    return next(item for item in items if item.label.startswith(label))


def test_synthetic_form_defaults_and_structured_export():
    app = AppTest.from_file(str(APP)).run()
    element(app.button, "Open built-in").click().run()
    assert not app.exception
    assert [tab.label for tab in app.tabs] == [
        "Overview", "Tool timeline", "Evidence views", "Assessment",
        "Validation & boundaries", "Human review notes",
    ]
    for label in ("Temporal Evidence", "Statistical Evidence", "Spatial Evidence",
                  "Space Weather", "Cross-framework Consistency"):
        assert element(app.selectbox, label).value == "not_reviewed"
    assert not app.checkbox
    element(app.text_input, "Reviewer").input("Training reviewer")
    element(app.selectbox, "Temporal Evidence").select("supported")
    element(app.selectbox, "Spatial Evidence").select("not_applicable")
    element(app.text_area, "Supporting Evidence").input("Training supporting note")
    element(app.text_area, "Contradictory Evidence").input("Training alternative")
    element(app.text_area, "Scientific Limitations").input("Training Pre-Spatial limitation")
    element(app.text_area, "Recommended Next Steps").input("Training next step")
    element(app.text_area, "Decision rationale").input("Training rationale")
    element(app.button, "Prepare independent").click().run()
    assert not app.exception
    review = app.session_state["human_review_export"]
    human = review["researcher_review"]
    assert human["disposition"] == "training_only"
    assert human["scientific_evidence_evaluation"] == {
        **dict.fromkeys(EVIDENCE_DIMENSIONS, "not_reviewed"),
        "temporal_evidence": "supported", "spatial_evidence": "not_applicable",
    }
    assert len(human["notes"]) == 4
    assert all(value.startswith("Training") for value in human["notes"].values())
    assert not any(review["authority"].values())


def test_real_form_acceptance_requires_criteria_and_citations(tmp_path):
    run = sample(tmp_path)
    app = AppTest.from_file(str(APP))
    app.session_state["replay_run"] = run
    app.session_state["replay_source_identity"] = source_identity(run)
    app.run()
    assert not app.exception
    element(app.text_input, "Reviewer").input("Researcher")
    element(app.selectbox, "Researcher Scientific Disposition").select("supported_under_explicit_researcher_criteria")
    element(app.text_area, "Decision rationale").input("Independent judgment")
    element(app.button, "Prepare independent").click().run()
    assert any("criteria and supporting citations are required" in err.value for err in app.error)
    element(app.text_area, "Explicit acceptance criteria").input("Explicit researcher criterion")
    element(app.text_area, "Supporting citations").input("Researcher reference R1:example")
    element(app.button, "Prepare independent").click().run()
    assert not app.exception
    human = app.session_state["human_review_export"]["researcher_review"]
    assert human["disposition"] == "supported_under_explicit_researcher_criteria"
    assert set(human["scientific_evidence_evaluation"].values()) == {"not_reviewed"}
    assert source_identity(run) == app.session_state["replay_source_identity"]
