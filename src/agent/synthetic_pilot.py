"""Additional operational guards around the existing reviewable controller.

Synthetic fixture only. No service startup, provider fallback, schema edits or
scientific dispatch. A live transport requires separate explicit authorization.
"""
from copy import deepcopy
import hashlib
from pathlib import Path

from .fact_registry import FactRegistry
from .ollama_model import OllamaModel, _json
from .reviewable_assessment import run_reviewable_agent
from .scientific_evidence_tools import definitions, strict_json
from .scientific_review_agent import _schema

FIXTURE = Path(__file__).resolve().parents[2] / 'examples/fixtures/synthetic_agent_pilot_v1.json'
FIXTURE_SHA256 = '6c2dce92c5e7b4fa4fc72ec75063413c2938508ef25761e8613b64e13931c35e'
LIMITS = dict(retrievals=2, revisions=1, requests=4, raw_result_bytes=768,
              cumulative_raw_result_bytes=1536, view_bytes=1536, cumulative_view_bytes=3072, draft_bytes=8192,
              feedback_bytes=1024, history_bytes=32768, request_bytes=30000,
              response_bytes=24576, assistant_content_bytes=512,
              num_ctx=40960, num_predict=8192, timeout_seconds=180)


class PilotStop(ValueError):
    pass


def size(value):
    return len(_json(value).encode('utf-8'))


def bounded(condition, reason):
    if not condition:
        raise PilotStop(reason)


def validate_fixture(path=FIXTURE):
    """Independent structural and Fact Registry checks; no evidence execution."""
    raw=Path(path).read_bytes()
    bounded(hashlib.sha256(raw).hexdigest()==FIXTURE_SHA256,'fixture_hash_mismatch')
    fixture=strict_json(raw)
    bounded(set(fixture)=={'fixture_id','nature','question','tools','scientific_approval','execution_eligible'},'fixture_structure')
    bounded(fixture['fixture_id']=='synthetic-agent-pilot-v1' and fixture['nature']=='entirely_fabricated_no_real_observations','fixture_identity')
    bounded(fixture['scientific_approval'] is False and fixture['execution_eligible'] is False,'fixture_authority')
    bounded(type(fixture['question']) is str and 0<len(fixture['question'].encode())<=512,'fixture_question')
    specs=definitions('pre_spatial')
    bounded(set(fixture['tools'])=={t['name'] for t in specs},'fixture_tools')
    examples={}
    for spec in specs:
        entry=fixture['tools'][spec['name']]
        bounded(set(entry)=={'arguments','result'},'fixture_entry')
        _schema(entry['arguments'],spec['parameters'])
        result=entry['result']
        bounded(set(result)=={'ok','data','sources'} and result['ok'] is True and result['sources']==[],'fixture_result')
        bounded(result['data']['evidence_nature']=='fabricated_synthetic_only' and
                result['data']['scientific_approval'] is False and result['data']['execution_eligible'] is False,'fixture_result_authority')
        bounded(type(result['data']['counts']['positive']) is int and result['data']['counts']['positive']==7,'fixture_values')
        bounded(size(result)<=LIMITS['raw_result_bytes'],'raw_result_limit')
        registry=FactRegistry();view=registry.register_result('R1',result,tool_name=spec['name'])
        bounded(size(view)<=LIMITS['view_bytes'],'view_limit')
        fid=view['fact_registry']['prefix']+':'+view['fact_registry']['tree']['counts'][1]['positive']
        bounded(registry.resolve(fid,{'R1':result})['value']==7,'fixture_citation')
        examples[spec['name']]=dict(raw_bytes=size(result),view_bytes=size(view),fact_id=fid,example=dict(observed_facts=[dict(fact_id=fid)],text='Fabricated count [['+fid+']].'))
    return fixture,dict(fixture_bytes=len(raw),fixture_sha256=hashlib.sha256(raw).hexdigest(),examples=examples,
                        evidence_schema_sha256=hashlib.sha256(_json(specs).encode()).hexdigest())


class SyntheticEvidence:
    mode='pre_spatial';case_adapter=False;case_config=None;bundle=None;case_binding=None;case_bundle=None
    epz_binding=None;reasoning_bindings={};status={};polarity_aligned=False
    def __init__(self,fixture,pin,root):
        self.fixture=deepcopy(fixture);self.pin=pin;self.root=Path(root)
        self.sources={'synthetic_fixture':dict(sha256=pin['fixture_sha256'],size_bytes=pin['fixture_bytes'])}
        self.executions=0;self.total_view_bytes=0;self.total_raw_bytes=0;self.expected_views={};self.events=[]
    def tool_definitions(self):return definitions('pre_spatial')
    def recheck(self):
        # Lock in-memory values against the verified fixture snapshot.
        bounded(hashlib.sha256(_json(self.fixture).encode()).hexdigest()==self.fixture_canonical_hash,'fixture_changed')
    def call(self,name,arguments):
        bounded(self.executions<LIMITS['retrievals'],'retrieval_limit')
        bounded(name in self.fixture['tools'],'unauthorized_tool')
        entry=self.fixture['tools'][name];args=strict_json(arguments)
        spec=next(t for t in self.tool_definitions() if t['name']==name)
        _schema(args,spec['parameters'])
        bounded(args==entry['arguments'],'unavailable_synthetic_arguments')
        result=deepcopy(entry['result'])
        bounded(size(result)<=LIMITS['raw_result_bytes'],'raw_result_limit')
        bounded(self.total_raw_bytes+size(result)<=LIMITS['cumulative_raw_result_bytes'],'cumulative_raw_result_limit')
        rid='R'+str(self.executions+1)
        view=FactRegistry().register_result(rid,result,tool_name=name)
        bounded(size(view)<=LIMITS['view_bytes'],'view_limit')
        bounded(self.total_view_bytes+size(view)<=LIMITS['cumulative_view_bytes'],'cumulative_view_limit')
        self.expected_views[rid]=view;self.total_view_bytes+=size(view);self.total_raw_bytes+=size(result);self.executions+=1
        self.events.append(dict(result_id=rid,tool=name,raw_bytes=size(result),view_bytes=size(view)))
        return result


class GuardedModel:
    def __init__(self,adapter,evidence):
        self.adapter=adapter;self.evidence=evidence;self.config=deepcopy(adapter.config)
        # Controller checks plus independent wrapper checks: stricter, never looser.
        self.config['history_bytes']=LIMITS['history_bytes'];self.config['pilot_limits']=dict(LIMITS)
        self.requests=0;self.drafts=0;self.reason=None;self.failure_diagnostic=None;self.audit=[]
    def respond(self,history,tools):
        self.failure_diagnostic=None
        try:
            self.evidence.recheck()
            bounded(self.requests<LIMITS['requests'],'request_limit')
            bounded(size(history)<=LIMITS['history_bytes'],'history_limit')
            published={};feedback=0
            for item in history:
                if item.get('type')=='function_call_output':
                    output=strict_json(item['output'])
                    if 'fact_registry' in output:
                        rid=output['fact_registry']['prefix'].split(':')[0]
                        bounded(rid not in published and output==self.evidence.expected_views.get(rid),'published_view_mismatch')
                        published[rid]=output
                    else:
                        feedback+=len(item['output'].encode())
            bounded(set(published)==set(self.evidence.expected_views),'missing_published_view')
            bounded(feedback<=LIMITS['feedback_bytes'],'feedback_limit')
            native_messages,_=self.adapter._history(history);native_tools,_=self.adapter._tools(tools)
            request=dict(model='qwen3:14b',messages=native_messages,tools=native_tools,stream=False,think=False,
                         options=dict(num_ctx=LIMITS['num_ctx'],num_predict=LIMITS['num_predict']))
            required=size(request)+1024+64*len(native_messages)+LIMITS['num_predict']
            bounded(size(request)<=LIMITS['request_bytes'],'request_size_limit')
            bounded(required<=LIMITS['num_ctx'],'context_limit')
            self.audit.append(dict(request=self.requests+1,history_bytes=size(history),request_bytes=size(request),admission_units=required,feedback_bytes=feedback))
            self.requests+=1
            response=self.adapter.respond(history,tools)
            call=response['calls'][0]
            bounded(size(response['assistant_items'][0]['content'])<=LIMITS['assistant_content_bytes'],'assistant_content_limit')
            name=call['name']
            if name=='submit_assessment_draft':
                bounded(self.drafts<1+LIMITS['revisions'],'revision_limit')
                bounded(len(call['arguments'].encode())<=LIMITS['draft_bytes'],'draft_limit')
                self.drafts+=1
            else:
                bounded(name in {t['name'] for t in definitions('pre_spatial')},'unauthorized_tool')
                bounded(not self.drafts,'retrieval_after_draft')
                bounded(self.evidence.executions<LIMITS['retrievals'],'retrieval_limit')
            return response
        except Exception as exc:
            diagnostic=getattr(self.adapter,'failure_diagnostic',None)
            self.reason=(str(exc) if type(exc) is PilotStop else 'adapter_'+diagnostic['code']
                         if diagnostic else 'adapter_or_protocol_failure')
            self.failure_diagnostic=dict(stage='synthetic_pilot',code=self.reason)
            raise


def run_pilot(output_dir,*,fixture_path=FIXTURE,transport=None,live_authorization=None,
              model_digest=None,runtime_version=None):
    """Delegate all assessment validation/finalization to the existing controller."""
    if transport is None and not live_authorization:
        raise ValueError('Separate explicit live authorization required')
    if transport is None and (not model_digest or not runtime_version):
        raise ValueError('Verified external runtime/model preparation declarations required')
    fixture,pin=validate_fixture(fixture_path)
    output=Path(output_dir)
    if output.exists():raise FileExistsError('Fresh pilot output required')
    evidence=SyntheticEvidence(fixture,pin,output.parent/'synthetic_fixture_only')
    evidence.fixture_canonical_hash=hashlib.sha256(_json(fixture).encode()).hexdigest()
    adapter=OllamaModel('qwen3:14b',num_ctx=LIMITS['num_ctx'],num_predict=LIMITS['num_predict'],
        timeout_seconds=LIMITS['timeout_seconds'],request_bytes=LIMITS['request_bytes'],response_bytes=LIMITS['response_bytes'],
        model_digest=model_digest,runtime_version=runtime_version,transport=transport)
    guarded=GuardedModel(adapter,evidence)
    original_transport=adapter._transport
    def observe(endpoint,body,timeout,cap):
        with (output/f'wire_request_{guarded.requests}.json').open('xb') as stream:stream.write(body)
        raw=original_transport(endpoint,body,timeout,cap)
        if type(raw) is bytes:
            with (output/f'wire_response_{guarded.requests}.json').open('xb') as stream:stream.write(raw)
        return raw
    adapter._transport=observe
    try:
        outcome=run_reviewable_agent(guarded,evidence,fixture['question'],output,
                                    max_revisions=LIMITS['revisions'],max_requests=LIMITS['requests'])
        reason=guarded.reason or outcome['stop_reason']
    except Exception as exc:
        reason=str(exc) if type(exc) is PilotStop else 'controller_or_fixture_failure'
        outcome=None
    report=dict(synthetic_only=True,fixture=pin,limits=dict(LIMITS),model=guarded.config,
        stop_reason=reason,outcome=outcome,requests=guarded.requests,retrievals=evidence.executions,
        draft_calls=guarded.drafts,raw_result_bytes=evidence.total_raw_bytes,view_bytes=evidence.total_view_bytes,events=evidence.events,audit=guarded.audit,
        scientific_approval=False,execution_eligible=False,live_authorization=live_authorization)
    output.mkdir(parents=True,exist_ok=True)
    with (output/'pilot_record.json').open('x',encoding='utf-8') as stream:stream.write(_json(report)+'\n')
    return report
