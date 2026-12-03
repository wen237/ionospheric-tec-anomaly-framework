"""Scoped observational limitations and genuine causal counterexamples."""
from pathlib import Path
import importlib.util
import json
import socket
import pytest
from src.agent.scientific_review_agent import _causal_language_requires_review

LIMITATIONS=[
    'The spatial denominator is full target observations, not an effective valid-detector count. Missing target and reference inputs are documented, while effective valid-detector counts are unavailable; finite availability and absent anomalies do not by themselves establish normal conditions.',
    'Kp and solar-radio-flux values repeated in hourly exports are not independent hourly measurements. The local weather inspection establishes index behavior within the selected window, not matched TEC/weather coincidence at every epoch.']

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('Offline review forbids network')
    monkeypatch.setattr(socket,'create_connection',forbidden)
    monkeypatch.setattr(socket.socket,'connect',forbidden)

@pytest.mark.parametrize('text',LIMITATIONS+[
    'Finite inputs do not by themselves establish valid normal observations.',
    'Input availability does not by itself prove normal conditions.',
    'A local weather inspection establishes index behavior within the inspected interval.',
    'The records establish index behavior within the requested window; attribution is unresolved.'])
def test_qualified_observational_limitations_are_not_causal_claims(text):
    assert not _causal_language_requires_review(text)

@pytest.mark.parametrize('text',[
    'Finite availability establishes normal conditions.',
    'These data prove unique earthquake causality.',
    'The TEC anomaly was caused by the earthquake.',
    'The measurements establish a physical earthquake mechanism.',
    'The signal predicts an earthquake.',
    'The inputs do not only establish earthquake causality.',
    'It is not true that finite availability does not by itself establish normal conditions.',
    'The local inspection establishes index behavior within the selected window and unique earthquake causality.',
    'The local inspection establishes index behavior within the selected window, confirming a seismic mechanism.',
    'The inspection establishes index behavior within the selected window, not just a unique seismic mechanism.',
])
def test_unsupported_or_ambiguous_compound_claims_still_require_review(text):
    # "not just" is an additive assertion, not an exclusion of mechanism.
    assert _causal_language_requires_review(text)

@pytest.mark.parametrize('prefix',LIMITATIONS)
@pytest.mark.parametrize('claim',['These data establish earthquake causality.','The anomaly predicts an earthquake.'])
def test_valid_limitation_never_exempts_a_later_causal_or_predictive_claim(prefix,claim):
    assert _causal_language_requires_review(prefix+' '+claim)

ROOT=Path(__file__).resolve().parents[2]
LOCAL=ROOT/'outputs/astra_run02_offline_review_20261125'
@pytest.mark.skipif(not (LOCAL/'replay_original.py').exists(),reason='Local-only original live attempt')
def test_exact_original_ast_ra_submission_passes_all_checks_after_scope_fix():
    spec=importlib.util.spec_from_file_location('astra_original_replay',LOCAL/'replay_original.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    result=module.replay()
    assert result['accepted_by_current_validator'] and result['issues']==[]
    assert result['successful_retrievals']==8 and result['model_turns']==9
    assert result['all_published_catalogs_match'] and result['original_argument_string_matches_saved_copy']
    raw=json.loads((LOCAL/'original_turn09_arguments.json').read_bytes())
    assert raw['limitations'][2]==LIMITATIONS[0] and raw['limitations'][4]==LIMITATIONS[1]
    assert result['original_status']=='flagged_abstention' and result['scientific_approval'] is False
