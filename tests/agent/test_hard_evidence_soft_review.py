"""Researcher-confirmed final boundary: evidence is checked, opinions reviewed."""
from copy import deepcopy
from types import SimpleNamespace
import pytest
from src.agent import scientific_review_agent as agent
from src.agent.reviewable_assessment import classify,Progress
from tests.agent.test_scientific_assessment_policy import assessment,RESULTS
from tests.agent.test_reviewable_assessment import setup,offline

@pytest.mark.parametrize('text',[
    'The TEC anomaly proves that the earthquake caused the ionospheric disturbance.',
    'This signal predicts earthquakes with verified skill.',
    'The evidence confirms a unique physical mechanism.',
    'A possible storm interaction may explain the observations.',
    'The precursor mechanism is controversial and remains untested.',
    'PEIA has been identified without claiming an independent physical proof.',
])
def test_interpretation_strength_never_rejects_evidence_consistent_submission(text):
    checked,flags=agent._check_assessment(assessment(text),deepcopy(RESULTS),SimpleNamespace(mode='post_spatial'))
    assert flags==[] and checked['evidence_validation']['passed']
    assert checked['evidence_validation']['scientific_interpretation_verified'] is False
    assert checked['scientific_inferences'][0]['text']==text

@pytest.mark.parametrize('text',[
    'This proves a unique earthquake mechanism.',
    'A possible interaction predicts earthquakes.',
    'The anomaly is caused by the earthquake.'
])
def test_strong_draft_reaches_human_review_without_revision(tmp_path,text):
    def interpretation(p):p['scientific_inferences'][0]['text']=text
    result,out,_,requests=setup(tmp_path,[interpretation])
    assert result['status']=='ready_for_human_review' and len(result['drafts'])==1
    assert result['scientific_approval'] is False and result['final_assessment_submissions']==1
    assert result['assessment']['scientific_inferences'][0]['text']==text
    assert text in (out/'scientific_assessment.md').read_text(encoding='utf-8')
    assert 'Model scientific interpretations - unverified' in (out/'scientific_assessment.md').read_text(encoding='utf-8')

def test_soft_classification_is_not_integrity_or_revision():
    findings=classify([dict(code='causal_or_predictive_narrative_requires_review',assessment_location='/text')])
    assert findings[0]['category']=='scientific_review'
    assert Progress().update(findings)=='human_review_required'
    assert classify([dict(code='scientific_semantic_mismatch')])[0]['category']=='integrity'
    for code in ('unreviewed_epz_interpretation','framework_identification_without_methodology_scope',
            'framework_identification_without_inspected_support','framework_identification_without_spatial_epz_evidence'):
        assert classify([dict(code=code)])[0]['category']=='scientific_review'

def test_interpretation_cannot_excuse_an_actual_false_observation():
    p=assessment('This proves earthquake causality.');p['observed_facts'][0]['value_json']='999'
    with pytest.raises(agent.AssessmentValidationError) as exc:
        agent._check_assessment(p,deepcopy(RESULTS),SimpleNamespace(mode='post_spatial'))
    assert 'unsupported_observed_value' in {i['code'] for i in exc.value.issues}
    assert all(i['code']!='causal_or_predictive_narrative_requires_review' for i in exc.value.issues)

def test_claim_of_unexecuted_framework_is_a_deterministic_failure():
    p=assessment('Framework D has passed.')
    with pytest.raises(agent.AssessmentValidationError) as exc:
        agent._check_assessment(p,deepcopy(RESULTS),SimpleNamespace(mode='pre_spatial',status={}))
    assert 'unexecuted_spatial_verification_claim' in {i['code'] for i in exc.value.issues}
