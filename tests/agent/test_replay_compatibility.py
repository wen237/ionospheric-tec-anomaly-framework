"""Offline saved-record compatibility; never invokes an Agent or a provider."""

import hashlib
import json
from pathlib import Path

import pytest

from src.agent.human_review_sidecar import ReviewError, prepare_review, source_identity
from src.agent.replay_view import ReplayError, load_replay
from tests.agent.test_human_review_sidecar import inputs

PROJECT = Path(__file__).resolve().parents[2]
SAVED = PROJECT / 'local-artifacts/llm01c3b2d_40k_preparation_20261215'


def write(path, value):
    path.write_text(json.dumps(value), encoding='utf-8')


def revised_run(tmp_path, count=2):
    """Fabricated saved records, not a new synthetic Agent execution."""
    root = tmp_path / 'replay'
    root.mkdir()
    rows = [dict(draft=i, validated=i == count-1,
                 decision='validated' if i == count-1 else 'revise',
                 validation_issues=[] if i == count-1 else [{'code': 'rejected'}])
            for i in range(count)]
    outcome = dict(drafts=rows, best_valid_draft=count-1,
                   status='ready_for_human_review', stop_reason='validated',
                   final_assessment_submissions=1, scientific_approval=False,
                   execution_eligible=False, assessment={'limitations': ['Fabricated fixture']})
    write(root / 'scientific_assessment.json', outcome)
    write(root / 'run_record.json', dict(outcome, model={
        'provider': 'ollama', 'inference_location': 'local', 'live': True, 'model': 'qwen3:14b'}))
    write(root / 'agent_trace.json', [dict(calls=[dict(name='submit_assessment_draft',
          call_id=f'call_{i}', arguments='{}')], usage={'eval_count': 1}) for i in range(count)])
    for row in rows:
        write(root / f"draft_{row['draft']:02d}.validation.json", row)
    return root


def annotate(run, disposition='needs_additional_evidence', identity=None):
    return prepare_review(run, inputs(disposition), loaded_identity=identity or source_identity(run))


@pytest.mark.parametrize('count', [2, 3, 6])
def test_explicit_final_revision_and_sidecar(tmp_path, count):
    run = load_replay(revised_run(tmp_path, count))
    assert run.final_draft_id == count-1
    assert run.validation['validated'] is True
    assert run.validations[0]['record']['validated'] is False
    assert len(run.validations) == count
    review = annotate(run)
    recorded = review['source']['recorded_agent_outcome']
    assert recorded['final_draft_id'] == count-1 and recorded['draft_validated'] is True
    assert not recorded['scientific_approval'] and not recorded['execution_eligible']
    assert not any(review['authority'].values())
    assert len([k for k in review['source']['artifact_digests'] if k.endswith('.validation.json')]) == count


@pytest.mark.parametrize('damage', [
    'missing', 'wrong_identity', 'duplicate_identity', 'malformed', 'conflicting_verdict',
    'extra', 'oversized_index', 'missing_final_id', 'conflicting_final_id', 'boolean_final_id',
    'unvalidated_final', 'wrong_stop', 'wrong_status', 'missing_trace_draft', 'duplicate_json_key',
])
def test_inconsistent_revisions_fail_closed(tmp_path, damage):
    root = revised_run(tmp_path)
    first, last = root/'draft_00.validation.json', root/'draft_01.validation.json'
    if damage == 'missing':
        last.unlink()
    elif damage in ('wrong_identity', 'duplicate_identity'):
        value = json.loads(last.read_text()); value['draft'] = 0 if damage == 'duplicate_identity' else 3
        write(last, value)
    elif damage == 'malformed':
        write(last, {'validated': 'true'})
    elif damage == 'conflicting_verdict':
        value = json.loads(first.read_text()); value['validated'] = True; write(first, value)
    elif damage in ('extra', 'oversized_index'):
        write(root / ('draft_02.validation.json' if damage == 'extra' else 'draft_99.validation.json'), {})
    elif damage == 'duplicate_json_key':
        last.write_text('{"validated":false,"validated":true,"validation_issues":[]}', encoding='utf-8')
    elif damage == 'missing_trace_draft':
        write(root/'agent_trace.json', [])
    else:
        for name in ('run_record.json', 'scientific_assessment.json'):
            value = json.loads((root/name).read_text())
            if damage == 'missing_final_id':
                value.pop('best_valid_draft')
            elif damage == 'conflicting_final_id':
                if name == 'run_record.json': value['best_valid_draft'] = 0
            elif damage == 'boolean_final_id': value['best_valid_draft'] = True
            elif damage == 'unvalidated_final': value['best_valid_draft'] = 0
            elif damage == 'wrong_stop': value['stop_reason'] = 'timeout'
            elif damage == 'wrong_status': value['status'] = 'failed'
            write(root/name, value)
    with pytest.raises(ReplayError):
        load_replay(root)


def test_unlinked_legacy_records_do_not_select_latest(tmp_path):
    root = revised_run(tmp_path)
    for name in ('run_record.json', 'scientific_assessment.json'):
        value = json.loads((root/name).read_text())
        value.pop('drafts'); value.pop('best_valid_draft'); write(root/name, value)
    run = load_replay(root)
    assert run.final_draft_id is None and run.validation is None
    assert run.validation_state == 'unknown_unlinked_multiple'
    assert annotate(run)['source']['recorded_agent_outcome']['draft_validated'] is None


@pytest.mark.parametrize('filename', ['draft_00.validation.json', 'draft_01.validation.json', 'pilot_record.json'])
def test_all_consumed_metadata_is_fingerprinted_and_stale_reviews_rejected(tmp_path, filename):
    root = revised_run(tmp_path)
    run = load_replay(root)
    identity = source_identity(run)
    path = root/filename
    if path.exists():
        path.write_text(path.read_text()+'\n', encoding='utf-8')
    else:
        write(path, {'synthetic_only': True})
    assert source_identity(run) != identity
    with pytest.raises(ReviewError, match='changed'):
        annotate(run, identity=identity)


def test_reloaded_identity_cannot_authorize_stale_in_memory_state(tmp_path):
    root = revised_run(tmp_path)
    run = load_replay(root)
    value = json.loads((root/'run_record.json').read_text()); value['model']['live'] = False
    write(root/'run_record.json', value)
    with pytest.raises(ReviewError, match='changed'):
        annotate(run, identity=source_identity(run))


@pytest.mark.parametrize('model,expected', [
    ({'provider':'ollama','inference_location':'local','live':True}, 'Local Ollama inference'),
    ({'provider':'openai','inference_location':'cloud','live':True}, 'OpenAI inference'),
    ({'provider':'fake','live':False}, 'Scripted FakeModel / offline'),
    ({'model':'qwen3:14b','live':True}, 'Unknown provider'),
    ({'provider':'ollama','inference_location':'cloud','live':True}, 'Unknown provider'),
    ({'live':False}, 'Offline / scripted (provider unknown'),
])
def test_provider_labels_use_provider_and_location(tmp_path, model, expected):
    root = revised_run(tmp_path)
    value = json.loads((root/'run_record.json').read_text()); value['model'] = model
    write(root/'run_record.json', value)
    assert load_replay(root).live_label.startswith(expected)


@pytest.mark.parametrize('usage', [{}, {'prompt_eval_count': 100}, {'eval_count': 0}, {'eval_count': True}])
def test_live_flag_alone_does_not_prove_completion(tmp_path, usage):
    root = revised_run(tmp_path)
    trace = json.loads((root/'agent_trace.json').read_text())
    for step in trace: step['usage'] = usage
    write(root/'agent_trace.json', trace)
    assert 'completion unverified' in load_replay(root).live_label


@pytest.fixture
def saved_pilot():
    if not (SAVED/'artifact_manifest.json').is_file():
        pytest.skip('Historical local synthetic artifacts are not distributed in Git')
    return SAVED/'execution/pilot'


def test_saved_pilot_readonly_identity_and_training_review(saved_pilot):
    manifest = json.loads((SAVED/'artifact_manifest.json').read_text())
    assert len(manifest) == 42

    def verify():
        for entry in manifest:
            data = (SAVED/entry['name']).read_bytes()
            assert len(data) == entry['bytes']
            assert hashlib.sha256(data).hexdigest() == entry['sha256']

    verify()
    run = load_replay(saved_pilot)
    assert run.synthetic_kind == 'live_synthetic_pilot'
    assert run.live_label == 'Local Ollama inference (recorded)'
    assert run.final_draft_id == 1 and run.validation['validated'] is True
    assert run.validations[0]['record']['validated'] is False
    assert run.status == 'ready_for_human_review'
    with pytest.raises(ReviewError, match='training_only'):
        annotate(run)
    review = annotate(run, 'training_only')
    assert review['source']['recorded_agent_outcome']['draft_validated'] is True
    assert 'pilot_record.json' in review['source']['artifact_digests']
    assert not any(review['authority'].values())
    verify()


@pytest.mark.parametrize('damage', [
    'outcome','model','fixture','requests','draft_calls','retrievals','authority','fixture_type',
    'limits','events','event_tool','event_id','event_size','cumulative','audit','admission',
    'sources','evidence_nature',
])
def test_pilot_metadata_cannot_be_substituted(tmp_path, saved_pilot, damage):
    # Mutate copies only. Historical saved artifacts remain read-only.
    root = tmp_path/'copy'; root.mkdir()
    for name in ('agent_trace.json','run_record.json','scientific_assessment.json',
                 'draft_00.validation.json','draft_01.validation.json','pilot_record.json'):
        (root/name).write_bytes((saved_pilot/name).read_bytes())
    pilot = json.loads((root/'pilot_record.json').read_text())
    if damage == 'outcome': pilot['outcome']['assessment']['limitations'] = ['Unrelated run']
    elif damage == 'model': pilot['model']['model'] = 'unrelated'
    elif damage == 'fixture': pilot['fixture']['fixture_sha256'] = '0'*64
    elif damage == 'fixture_type': pilot['fixture'] = []
    elif damage == 'authority': pilot['scientific_approval'] = True
    elif damage == 'limits': pilot['limits']['num_ctx'] = 65536
    elif damage == 'events': pilot['events'] = []
    elif damage == 'event_tool': pilot['events'][0]['tool'] = 'execute_framework_d'
    elif damage == 'event_id': pilot['events'][0]['result_id'] = 'R99'
    elif damage == 'event_size': pilot['events'][0]['raw_bytes'] = 0
    elif damage == 'cumulative': pilot['raw_result_bytes'] = 0
    elif damage == 'audit': pilot['audit'] = []
    elif damage == 'admission': pilot['audit'][0]['admission_units'] = 999999
    elif damage == 'sources':
        value = json.loads((root/'run_record.json').read_text()); value['sources'] = {}
        write(root/'run_record.json', value)
    elif damage == 'evidence_nature':
        value = json.loads((root/'agent_trace.json').read_text())
        value[0]['result']['data']['evidence_nature'] = 'unrelated'
        write(root/'agent_trace.json', value)
    else: pilot[damage] = 99
    write(root/'pilot_record.json', pilot)
    with pytest.raises(ReplayError): load_replay(root)


def test_no_validated_final_remains_explicit(tmp_path):
    root = revised_run(tmp_path)
    for name in ('run_record.json', 'scientific_assessment.json'):
        value = json.loads((root/name).read_text())
        value.update(best_valid_draft=None, status='needs_revision',
                     final_assessment_submissions=0, assessment=None, stop_reason='revision_budget_exhausted')
        value['drafts'][1].update(validated=False, decision='needs_revision', validation_issues=[{'code':'rejected'}])
        write(root/name, value)
    write(root/'draft_01.validation.json', value['drafts'][1])
    run = load_replay(root)
    assert run.validation_state == 'no_validated_final' and run.final_draft_id is None
    assert annotate(run)['source']['recorded_agent_outcome']['draft_validated'] is None


def test_model_synthetic_self_declaration_is_not_pilot_authorization(tmp_path):
    root = revised_run(tmp_path)
    value = json.loads((root/'run_record.json').read_text()); value['model']['synthetic_only'] = True
    write(root/'run_record.json', value)
    assert load_replay(root).synthetic_kind == 'ordinary_record'
    write(root/'pilot_record.json', {'synthetic_only':True})
    with pytest.raises(ReplayError): load_replay(root)


def test_saved_live_declaration_without_output_usage_is_unconfirmed(tmp_path, saved_pilot):
    root = tmp_path/'copy'; root.mkdir()
    for name in ('agent_trace.json','run_record.json','scientific_assessment.json',
                 'draft_00.validation.json','draft_01.validation.json','pilot_record.json'):
        (root/name).write_bytes((saved_pilot/name).read_bytes())
    trace = json.loads((root/'agent_trace.json').read_text())
    for step in trace: step['usage'] = {'prompt_eval_count':100}
    write(root/'agent_trace.json', trace)
    run = load_replay(root)
    assert run.synthetic_kind == 'unconfirmed_synthetic_pilot' and run.synthetic_only
    assert 'completion unverified' in run.live_label
    with pytest.raises(ReviewError, match='training_only'): annotate(run)


def test_saved_pilot_headless_gui(saved_pilot):
    pytest.importorskip('streamlit.testing.v1')
    from streamlit.testing.v1 import AppTest
    run = load_replay(saved_pilot)
    app = AppTest.from_file(str(PROJECT/'apps/scientific_agent_replay.py'))
    app.session_state['replay_run'] = run
    app.session_state['replay_source_identity'] = source_identity(run)
    app.run()
    assert not app.exception
    rendered = '\n'.join(x.value for x in app.markdown)
    assert 'Draft 00: rejected' in rendered and 'Draft 01: validated' in rendered
    assert '**Scientific approval (recorded):** `False`' in rendered
    assert '**Execution eligibility (recorded):** `False`' in rendered
    assert any('Local Ollama inference (recorded)' in x.value for x in app.caption)
    assert any('Fabricated synthetic-only' in x.value for x in app.warning)
    assert any(x.value == 'ready_for_human_review' for x in app.metric)
    disposition = next(x for x in app.selectbox if x.label == 'Researcher Scientific Disposition')
    assert disposition.value == 'training_only' and disposition.options == ['Training only']
    assert run.record['scientific_approval'] is False and run.record['execution_eligible'] is False
