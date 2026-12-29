"""Read-only saved B3/B4 contract regressions; no detectors, models or network.

The archived packets are local-only scientific inputs, never synthesized if absent.
Page arrival order is immaterial; native row order and indexed slices are strict.
"""
from copy import copy, deepcopy
import json
from pathlib import Path
import socket

import pytest

from src.agent.fact_registry import FactRegistry, FactReferenceError, PROTOCOL
from src.agent.polarity_context import approved_context, present
from src.agent.scientific_evidence_tools import EvidenceTools, compact
from src.agent.scientific_review_agent import _abstention, _check_assessment, AssessmentValidationError
from src.agent.temporal_window_pages import complete_parents, inspect_page
from src.workflow.scientific_case import canonical

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / 'outputs/case04_planning_20261219/frozen_plan.json'
WINDOW = dict(start_utc='2011-03-01T00:00:00Z', end_utc='2011-03-10T23:00:00Z', inclusive_hours=240)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*a, **k):
        raise AssertionError('Network/model/detector use is forbidden')
    from src.agent.scientific_review_agent import OpenAIModel
    from src.temporal_anomaly import temporal_anomaly
    from src.spatial_verification import spatial_anomaly
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(socket.socket, 'connect', forbidden)
    monkeypatch.setattr(OpenAIModel, '__init__', forbidden)
    monkeypatch.setattr(temporal_anomaly, 'detect_temporal_anomalies', forbidden)
    monkeypatch.setattr(spatial_anomaly, 'compute_spatial_anomalies', forbidden)
    monkeypatch.setattr(spatial_anomaly, 'compute_hourly_spatial_anomalies', forbidden)


@pytest.fixture
def cases():
    if not PLAN.is_file():
        pytest.skip('Local-only frozen B3/B4 packets unavailable')
    plan = json.loads(PLAN.read_text())
    result = {}
    for stage in (3, 4):
        s = plan['stages'][str(stage)]
        if not (ROOT / s['case_configuration_file']).is_file():
            pytest.skip('Local-only bound case configuration unavailable')
        result[stage] = EvidenceTools(s['evidence_root'], s['mode'], case_config=s['case_configuration_file'],
            case_bundle_binding=s['case_binding'], reasoning_bindings=s['reasoning_bindings'],
            polarity_aligned=s['polarity_aligned'])
    return result


def pages(e, window=WINDOW):
    args = {k: window[k] for k in ('start_utc', 'end_utc')}
    # Presentation context contains references to host selections. Tampering tests
    # must damage a returned copy, never the trusted in-memory packet itself.
    results = {f'R{i+1}': deepcopy(e.call('inspect_temporal_window_page', compact(dict(args, page_index=i)))) for i in range(2)}
    assert all(r['ok'] is True for r in results.values())
    return results


def payload(data):
    return {k:v for k,v in data.items() if k not in ('case_id','evidence_nature')}


def test_previous_raw_comparator_rejection_and_exact_corrected_presentation(cases):
    e = cases[4]
    results = pages(e)
    for i, result in enumerate(results.values()):
        raw = inspect_page(e, dict(start_utc=WINDOW['start_utc'], end_utc=WINDOW['end_utc'], page_index=i))
        actual = payload(result['data'])
        assert canonical(actual) != canonical(raw)  # The exact former comparator.
        assert set(actual) - set(raw) == {'assessment_context'}
        assert canonical(actual) == canonical(present(raw, 'inspect_temporal_window_page', approved_context(e)))
    assert complete_parents(results, e) == {canonical(WINDOW): {'R1', 'R2'}}
    parent = results['R1']['data']['parent']
    assert [len(r['data']['observations']) for r in results.values()] == [84, 36]
    assert parent['counts'] == dict(positive=91, negative=0, valid_normal=29, unclassifiable=0, missing_timestamp=0)
    assert parent['native_alignment']['cadence_hours'] == 2
    assert parent['saved_observation_count'] == 120
    assert results['R2']['data']['observations'][-1]['timestamp_utc'] == '2011-03-10T22:00:00Z'
    assert results['R1']['data']['parent_id'] == results['R2']['data']['parent_id']


@pytest.mark.parametrize('damage', [
    'missing_page', 'duplicate_page', 'reordered_rows', 'swapped_page_indices', 'duplicate_epoch',
    'timestamp', 'parent_id', 'count', 'source_hash', 'source_artifact', 'case_hash', 'case_id',
    'window', 'observation_count', 'classification', 'missing_row', 'extra_field',
    'missing_context', 'forged_context', 'polarity', 'cluster', 'selected_window', 'execution',
    'approval', 'unknown_context_field', 'page_count', 'native_cadence'])
def test_complete_parent_rejects_scientific_and_host_tampering(cases, damage):
    e = cases[4]
    results = pages(e)
    d = results['R2']['data']
    if damage == 'missing_page': del results['R2']
    elif damage == 'duplicate_page': results['R3'] = deepcopy(results['R1'])
    elif damage == 'reordered_rows': d['observations'].reverse()
    elif damage == 'swapped_page_indices':
        results['R1']['data']['page']['index'], d['page']['index'] = 1, 0
    elif damage == 'duplicate_epoch': d['observations'][0] = deepcopy(results['R1']['data']['observations'][-1])
    elif damage == 'timestamp': d['observations'][0]['timestamp_utc'] = '2011-03-08T01:00:00Z'
    elif damage == 'parent_id': d['parent_id'] = '0' * 64
    elif damage == 'count': d['parent']['counts']['positive'] += 1
    elif damage == 'source_hash': d['parent']['source']['sha256'] = '0' * 64
    elif damage == 'source_artifact': d['parent']['source']['artifact'] = 'forged.json'
    elif damage == 'case_hash': d['parent']['case_configuration_sha256'] = '0' * 64
    elif damage == 'case_id': d['parent']['case_id'] = 'afghanistan_2022'
    elif damage == 'window': d['parent']['window']['end_utc'] = '2011-03-09T23:00:00Z'
    elif damage == 'observation_count': d['parent']['saved_observation_count'] = 240
    elif damage == 'classification': d['observations'][0]['classification'] = 'negative'
    elif damage == 'missing_row': d['observations'].pop()
    elif damage == 'extra_field': d['complete'] = True
    elif damage == 'missing_context': del d['assessment_context']
    elif damage == 'forged_context': d['assessment_context'] = {}
    elif damage == 'polarity': d['assessment_context']['A']['primary_polarity'] = 'negative'
    elif damage == 'cluster': d['assessment_context']['A']['selected_cluster_id'] = 0
    elif damage == 'selected_window': d['assessment_context']['A']['window']['start_utc'] = '2011-03-02T00:00:00Z'
    elif damage == 'execution': d['assessment_context']['A']['execution_eligible'] = True
    elif damage == 'approval': d['assessment_context']['A']['approval_origin'] = 'LLM approved'
    elif damage == 'unknown_context_field': d['assessment_context']['A']['confirmed_precursor'] = True
    elif damage == 'page_count': d['page']['count'] = 1
    elif damage == 'native_cadence': d['parent']['native_alignment']['cadence_hours'] = 1
    assert complete_parents(results, e) == {}


def test_arrival_order_is_not_native_order(cases):
    e = cases[4]
    results = pages(e)
    assert complete_parents(dict(reversed(list(results.items()))), e) == complete_parents(results, e)


def test_expected_context_does_not_trust_cached_or_returned_context(cases, monkeypatch):
    e = copy(cases[4])
    results = pages(e)
    e.assessment_context = {'A': {'execution_eligible': True}}
    assert len(complete_parents(results, e)) == 1  # Independently rederive trusted selection.
    e.status = dict(e.status, previews='unavailable')
    assert complete_parents(results, e) == {}  # Fail closed if trusted reconstruction fails.


def submission(e, window=WINDOW):
    results = pages(e, window)
    results['R3'] = e.call('list_candidate_windows', '{}')
    assert results['R3']['ok']
    registry = FactRegistry(scientific_roles=True)
    for rid, result in results.items():
        registry.register_result(rid, result, tool_name='list_candidate_windows' if rid == 'R3' else 'inspect_temporal_window_page')
    refs = [dict(fact_id=registry.fact_id_for(rid, '/data/parent/counts/positive')) for rid in ('R1','R2')]
    p = _abstention('Review complete saved temporal evidence before any new selection.')
    p.update(citation_protocol=PROTOCOL, observational_claims=[], observed_facts=deepcopy(refs))
    p['recommendation'].update(action='propose_follow_up', evidence=deepcopy(refs))
    p['follow_up_experiments'] = [dict(scientific_question='What independent spatial review is warranted?',
        supporting_evidence=deepcopy(refs), reason_for_investigation='Inspect temporal coverage alongside saved spatial and weather alternatives.',
        experiment_type='spatial_window_investigation', proposed_experiment='Researcher review of the complete inspected interval.',
        proposed_windows=[dict(fact_id=registry.fact_id_for('R1', '/data/parent/window'))],
        evaluation_criteria=['Compare spatial distributions and geomagnetic alternatives.'],
        scientific_limitations=['Temporal completeness alone cannot establish physical attribution or a new approved selection.'],
        human_approval_required=True, execution_eligible=False)]
    return p, results, registry


def test_real_checker_accepts_properly_cited_spatial_follow_up(cases):
    p, results, registry = submission(cases[4])
    checked, flags = _check_assessment(p, results, cases[4], reasoning_enabled=True, fact_registry=registry)
    assert flags == []
    proposal = checked['follow_up_experiments'][0]
    assert proposal['evidence_role'] == 'agent_exploratory_proposal'
    assert proposal['execution_eligible'] is False
    assert proposal['window_relationships'][0]['execution_authorized'] is False


def test_alternate_valid_query_never_becomes_new_approved_selection(cases):
    alternate = dict(WINDOW, start_utc='2011-03-02T00:00:00Z', inclusive_hours=216)
    p, results, registry = submission(cases[4], alternate)
    assert len(complete_parents(results, cases[4])) == 1
    assert results['R1']['data']['parent']['saved_observation_count'] == 108
    assert results['R1']['data']['assessment_context']['A']['window'] == WINDOW
    checked, flags = _check_assessment(p, results, cases[4], reasoning_enabled=True, fact_registry=registry)
    assert flags == []
    relation = checked['follow_up_experiments'][0]['window_relationships'][0]
    assert relation['researcher_approved'] is False
    assert relation['execution_authorized'] is False


@pytest.mark.parametrize('damage, expected', [
    ('missing_citation','parent_proposal_requires_all_page_citations'),
    ('missing_preview','candidate_previews_not_inspected'),
    ('fabricated_fact','unknown_or_uninspected_fact_id'),
    ('changed_source','stale_or_changed_fact_result'),
    ('changed_context','stale_or_changed_fact_result')])
def test_real_checker_citation_and_registry_strictness(cases, damage, expected):
    p, results, registry = submission(cases[4])
    if damage == 'missing_citation': p['follow_up_experiments'][0]['supporting_evidence'].pop()
    elif damage == 'missing_preview': del results['R3']
    elif damage == 'fabricated_fact': p['observed_facts'][0]['fact_id'] = 'R1:forged:zz'
    elif damage == 'changed_source': results['R1']['sources'][0]['sha256'] = '0' * 64
    elif damage == 'changed_context': results['R1']['data']['assessment_context']['A']['execution_eligible'] = True
    with pytest.raises(AssessmentValidationError) as error:
        _check_assessment(p, results, cases[4], reasoning_enabled=True, fact_registry=registry)
    assert expected in {i['code'] for i in error.value.issues}


def test_registry_identity_includes_host_context_and_exact_values(cases):
    p, results, registry = submission(cases[4])
    fid = p['observed_facts'][0]['fact_id']
    assert registry.resolve(fid, results)['value'] == 91
    identical = FactRegistry(scientific_roles=True)
    identical.register_result('R1', deepcopy(results['R1']), tool_name='inspect_temporal_window_page')
    assert identical.fact_id_for('R1','/data/parent/counts/positive') == fid
    results['R1']['data']['parent']['counts']['positive'] = 92
    with pytest.raises(FactReferenceError): registry.resolve(fid, results)


def test_b3_nonaligned_behavior_unchanged(cases):
    e = cases[3]
    assert e.polarity_aligned is False
    results = pages(e)
    assert all('assessment_context' not in r['data'] for r in results.values())
    assert complete_parents(results, e) == {canonical(WINDOW): {'R1','R2'}}
    del results['R2']
    assert complete_parents(results, e) == {}
