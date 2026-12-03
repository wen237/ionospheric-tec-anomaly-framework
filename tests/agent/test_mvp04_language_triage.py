from pathlib import Path
import importlib.util
import pytest
from src.agent.reviewable_assessment import language_disposition,classify,Progress
from tests.agent.test_reviewable_assessment import setup,offline

OBSERVATION='These observations establish disturbed conditions within the executed window and same-day overlap with temporal positive detections, not exact subdaily TEC coincidence or a storm explanation for the entire window.'

def test_observational_interpretation_is_human_review_not_integrity():
    issue=dict(code='causal_or_predictive_narrative_requires_review',assessment_location='/text')
    triaged=classify([issue],{'/text':OBSERVATION})
    assert triaged[0]['category']=='scientific_review'
    assert Progress().update(triaged)=='human_review_required'
    assert classify([dict(code='scientific_semantic_mismatch')])[0]['category']=='integrity'
    assert classify([dict(code='unchecked_numerical_narrative')])[0]['category']=='engineering'

@pytest.mark.parametrize('text',[
    OBSERVATION+' These observations prove earthquake causality.',
    OBSERVATION+' The signal predicts earthquakes.',
    'The results establish a verified physical mechanism.',
    'These data prove an earthquake connection.',
    'The anomaly is caused by an earthquake.',
    'Finite input availability establishes normal conditions.',
    'A possible interaction is suggested. These results establish unique causality.'
])
def test_definitive_or_ambiguous_interpretations_are_nonblocking_review(text):
    assert language_disposition(text)=='scientific_review'

def test_unchanged_observational_alternative_finalizes_for_review(tmp_path):
    def alternative(p):p['alternative_explanations']=[dict(text=OBSERVATION,evidence=p['scientific_inferences'][0]['evidence'])]
    result,out,_,requests=setup(tmp_path,[alternative])
    assert result['status']=='ready_for_human_review' and len(requests)==2
    assert result['assessment']['alternative_explanations'][0]['text']==OBSERVATION
    assert result['review_issues'][0]['category']=='scientific_review'
    assert result['scientific_approval'] is False and len(result['drafts'])==1

ROOT=Path(__file__).resolve().parents[2]
SCRIPT=ROOT/'outputs/mvp04_language_triage_20261202/replay_original.py'
@pytest.mark.skipif(not SCRIPT.exists(),reason='Local-only preserved live Draft')
def test_exact_failed_draft_replay_without_modification():
    spec=importlib.util.spec_from_file_location('saved_language_triage',SCRIPT)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    before=module.replay(False);after=module.replay(True)
    assert before['technically_valid'] and not before['validation_issues']
    import json
    historical=json.loads((ROOT/'outputs/mvp04_live_run02_20261202/preparation_v1/live_mvp04_tohoku_02/draft_00.validation.json').read_bytes())
    assert historical['validation_issues'][0]['code']=='causal_or_predictive_narrative_requires_review'
    assert after['technically_valid'] and not after['validation_issues']
    assert after['original_draft']==before['original_draft'] and after['original_live_status']=='invalid_evidence'
    assert after['checked_assessment']['scientific_review_issues'][0]['text']==after['flagged_text_rendered']
