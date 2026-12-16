"""CLI integration through existing controllers, synthetic saved fixtures only."""
import json
import socket
import pytest
from examples import run_afghanistan_mvp_agent as cli
from src.agent import ollama_model as native
from src.agent.scientific_review_agent import _abstention, FakeModel
from tests.agent.test_scientific_review_agent import pre_root
from tests.workflow.test_select_afghanistan_mvp_window import bundle_factory, modern_dir
from tests.workflow.test_planning_evidence import historical


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*a, **k): raise AssertionError('Network/provider execution forbidden')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(socket.socket, 'connect', forbidden)
    monkeypatch.setattr(cli, 'OpenAIModel', forbidden)


def arguments(root, output):
    return ['--mode','pre_spatial','--evidence-root',str(root),'--output-dir',str(output)]


@pytest.mark.parametrize('extra', [
    ['--backend','ollama','--live'],
    ['--backend','ollama','--fake-script','missing'],
    ['--backend','fake','--live','--model','x'],
    ['--backend','openai','--fake-script','missing'],
    ['--live','--model','x','--ollama-num-ctx','8192'],
    ['--backend','ollama','--live','--model','qwen3:14b','--citation-protocol','legacy_json_pointer'],
    ['--backend','ollama','--live','--model','qwen3:14b','--model-profile','astra-high'],
    ['--backend','ollama','--live','--model','qwen3:14b','--ollama-endpoint','http://example.com:11434/api/chat'],
    ['--backend','ollama','--live','--model','qwen3:14b','--ollama-num-predict','0'],
])
def test_invalid_combinations_fail_before_evidence(tmp_path, monkeypatch, extra):
    monkeypatch.setattr(cli,'EvidenceTools',lambda *a,**k: pytest.fail('Evidence opened before argument rejection'))
    with pytest.raises(SystemExit) as error:
        cli.main(arguments(tmp_path/'missing',tmp_path/'out')+extra)
    assert error.value.code == 2
    assert not (tmp_path/'out').exists()


@pytest.mark.parametrize('reviewable', [False, True])
@pytest.mark.parametrize('failure', [None,'timeout','malformed','invalid_call'])
def test_ollama_cli_controller_provenance_and_fail_closed(pre_root,tmp_path,monkeypatch,reviewable,failure):
    requests=[]; constructed=[]
    real_class=cli.OllamaModel
    def construct(*a,**kw):
        constructed.append((a,kw));return real_class(*a,**kw)
    monkeypatch.setattr(cli,'OllamaModel',construct)
    def transport(endpoint,body,timeout,cap):
        request=json.loads(body);requests.append(request)
        if failure=='timeout':raise TimeoutError('sensitive prompt')
        if failure=='malformed':return b'{'
        payload=_abstention('Insufficient synthetic evidence; researcher review required.')
        payload['citation_protocol']='fact_registry_v1'
        if reviewable:payload.update(follow_up_experiments=[],exploratory_hypotheses=[])
        name='submit_assessment_draft' if reviewable else 'submit_assessment'
        if failure=='invalid_call': name='execute_framework_d'
        return json.dumps(dict(model='qwen3:14b',done=True,done_reason='stop',message=dict(role='assistant',content='',
            tool_calls=[dict(id='native_cli_1',function=dict(index=0,name=name,arguments=payload))]),prompt_eval_count=100,eval_count=30)).encode()
    monkeypatch.setattr(native,'_http_transport',transport)
    out=tmp_path/'out'
    args=arguments(pre_root,out)+['--backend','ollama','--live','--model','qwen3:14b',
        '--ollama-num-ctx','65536','--ollama-num-predict','4096',
        '--ollama-model-digest','sha256:'+'b'*64,'--ollama-runtime-version','0.40.22']
    if reviewable:args+=['--reviewable-assessment']
    cli.main(args)
    record=json.loads((out/'run_record.json').read_bytes())
    model=record['model']
    assert model['provider']=='ollama' and model['live'] is True and model['inference_location']=='local'
    assert model['model']=='qwen3:14b' and model['adapter']=='ollama-native-chat-v1.1'
    assert model['runtime_version']=='0.40.22' and model['model_digest']=='sha256:'+'b'*64
    assert model['identity_status']['independently_verified'] is False
    assert model['sampling_configuration']['mode']=='inherited_runtime_model_defaults'
    assert model['sampling_configuration']['effective_values'] is None
    assert not model['thinking'] and not model['streaming'] and model['max_retries']==0
    assert constructed[0][1]['num_ctx']==65536 and constructed[0][1]['num_predict']==4096
    assert constructed[0][1]['timeout_seconds']==180
    assert requests[0]['options']==dict(num_ctx=65536,num_predict=4096)
    assert len(requests)==1 and not record['execution_eligible']
    if reviewable:assert not record['scientific_approval']
    if failure:
        assert record['status'] != 'ready_for_human_review'
        assert 'sensitive prompt' not in json.dumps(record)
    else:
        assert record['status']==('ready_for_human_review' if reviewable else 'submitted_for_researcher_review')
        if not reviewable:assert record['citation_protocol']=='fact_registry_v1' and record['live_model_called'] is True
    # Existing freshness check prevents another model request.
    with pytest.raises(SystemExit):cli.main(args)
    assert len(requests)==1


@pytest.mark.parametrize('backend', ['openai','fake'])
@pytest.mark.parametrize('explicit', [False,True])
def test_existing_modes_preserved(pre_root,tmp_path,monkeypatch,backend,explicit):
    payload=_abstention('Synthetic abstention.')
    if backend=='openai':payload['citation_protocol']='fact_registry_v1'
    calls=[[dict(name='submit_assessment',arguments=json.dumps(payload),call_id='scripted')]]
    args=arguments(pre_root,tmp_path/'out')
    if explicit:args+=['--backend',backend]
    if backend=='fake':
        script=tmp_path/'fake.json';script.write_text(json.dumps(calls),encoding='utf-8')
        args+=['--fake-script',str(script)]
    else:
        def construct(model,**kw):
            result=FakeModel(calls);result.config.update(provider='openai',live=True,model=model);return result
        monkeypatch.setattr(cli,'OpenAIModel',construct)
        args+=['--live','--model','explicit-openai']
    monkeypatch.setattr(cli,'OllamaModel',lambda *a,**kw:pytest.fail('Unexpected provider switch'))
    cli.main(args)
    record=json.loads((tmp_path/'out/run_record.json').read_bytes())
    assert record['model']['provider']==backend
    assert record['live_model_called']==(backend=='openai')


@pytest.mark.parametrize('reviewable',[False,True])
def test_small_default_context_rejects_complex_agent_schema_without_transport(pre_root,tmp_path,monkeypatch,reviewable):
    monkeypatch.setattr(native,'_http_transport',lambda *a:pytest.fail('Oversized context reached transport'))
    out=tmp_path/'out'
    args=arguments(pre_root,out)+['--backend','ollama','--live','--model','qwen3:14b']
    if reviewable:args+=['--reviewable-assessment']
    cli.main(args)
    record=json.loads((out/'run_record.json').read_bytes())
    assert record['model']['num_ctx']==8192 and record['model']['max_output_tokens']==256
    assert record['status'] != 'ready_for_human_review'
    assert record['model']['identity_status']['model_digest']=='not_provided'
    if reviewable:
        diagnostic=json.loads((out/'adapter_error.json').read_bytes())
        assert diagnostic['code']=='context_limit'
