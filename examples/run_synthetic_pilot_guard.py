"""External execution guard. Default/offline mode never contacts a model.

Fresh live use requires a separately approved preparation directory and explicit
authorization. The failed LLM-01C-3B-2B script and records remain unchanged.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from src.agent.pilot_access_guard import PilotFence,verified_resource,gpu_query
from src.agent import synthetic_pilot as pilot,ollama_model as native


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts',type=Path,required=True)
    parser.add_argument('--resource-pin',type=Path,required=True)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--authorization',help='Separate researcher approval record; never a model argument')
    args=parser.parse_args(argv)
    root=args.artifacts.resolve();root.mkdir(parents=True,exist_ok=False)
    pin=json.loads(args.resource_pin.read_text(encoding='utf-8-sig'))
    resource=verified_resource(pin)
    fixture,fixture_pin=pilot.validate_fixture()
    preparation=None;server_log=None;log_offset=0
    if args.execute:
        if not args.authorization:parser.error('Separate live authorization required')
        # Independent metadata/log verification must be saved BEFORE invocation.
        preparation=json.loads((args.resource_pin.parent/'live_preparation.json').read_text(encoding='utf-8-sig'))
        if (preparation.get('runtime_version')!='0.40.22' or preparation.get('model')!='qwen3:14b'
                or preparation.get('fixture_sha256')!=fixture_pin['fixture_sha256']
                or preparation.get('cloud_disabled') is not True or preparation.get('loopback_owner_verified') is not True):
            raise ValueError('live_preparation_incomplete')
        if preparation.get('limits')!=pilot.LIMITS or not preparation.get('source_pins'):
            raise ValueError('live_preparation_pins_missing')
        for name,pin_hash in preparation['source_pins'].items():
            if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=pin_hash:
                raise ValueError('live_source_pin_changed')
        server_log=Path(preparation['server_log']).resolve()
        if not server_log.is_relative_to(args.resource_pin.parent.resolve()) or server_log.suffix!='.log':
            raise ValueError('server_log_scope')
        log_offset=server_log.stat().st_size
    fence=PilotFence(root,pilot.FIXTURE,[Path(__file__).resolve().parents[1]/'src',Path(sys.prefix),Path(sys.base_prefix)],resource,
                     readonly_files=() if server_log is None else (server_log,))
    sys.addaudithook(fence)
    # Test the actual installed hook before any permitted resource probe.
    for path in (root.parent/'forbidden.npy',Path(__file__).resolve().parents[1]/'outputs/forbidden.json'):
        try:path.open('rb');raise AssertionError('file_fence_failed')
        except PermissionError:pass
    first=gpu_query(resource,root)
    (root/'offline_resource_check.json').write_text(json.dumps(dict(resource_pin=pin,gpu=first,fixture=fixture_pin),indent=2),encoding='utf-8')
    if not args.execute:
        print(json.dumps(dict(mode='offline_resource_only',model_requests=0,gpu=first)));return
    import http.client
    checks=[];count=0;original=native._http_transport
    def check_log():
        current=server_log.stat().st_size
        if current<log_offset or current-log_offset>1024*1024:raise ValueError('runtime_log_budget')
        with server_log.open('rb') as stream:
            stream.seek(log_offset);text=stream.read(1024*1024+1).decode('utf-8',errors='replace')
        # Do not confuse the --context-shift configuration flag with an actual shift.
        if re.search(r'context shift,|truncating (?:input|prompt)|input (?:was )?truncated|n_discard\s*=\s*[1-9]',text,re.I):
            raise ValueError('runtime_context_shift')
    def state(required):
        c=http.client.HTTPConnection('127.0.0.1',11434,timeout=10)
        try:
            c.request('GET','/api/ps');response=c.getresponse()
            if response.status!=200:raise ValueError('metadata_status')
            raw=response.read(16385)
            if len(raw)>16384:raise ValueError('metadata_size')
            data=json.loads(raw)
        finally:c.close()
        models=data['models']
        if not models and not required:return data
        if len(models)!=1:raise ValueError('loaded_model_count')
        model=models[0]
        if model['name']!='qwen3:14b' or model['digest']!=preparation['model_digest'].removeprefix('sha256:'):
            raise ValueError('loaded_model_identity')
        if model['context_length']!=40960:raise ValueError('loaded_context')
        if model['size_vram']!=model['size']:raise ValueError('cpu_offload_forbidden')
        return data
    def checked(endpoint,body,timeout,cap):
        nonlocal count
        if count>=4:raise ValueError('external_request_limit')
        check_log();before=gpu_query(resource,root);loaded=state(count>0)
        if count==0 and loaded['models']:raise ValueError('fresh_unloaded_runtime_required')
        if before['free_mib']<(18432 if count==0 else 2048):raise ValueError('gpu_pressure')
        # Recheck resource image against its independent pin before each request.
        verified_resource(pin)
        checks.append(dict(request=count+1,before_gpu=before,before_loaded=loaded))
        count+=1
        raw=original(endpoint,body,timeout,cap)
        (root/f'observed_response_{count}.json').write_bytes(raw)
        loaded=state(True);after=gpu_query(resource,root);check_log()
        checks[-1].update(after_gpu=after,after_loaded=loaded)
        if after['free_mib']<2048:raise ValueError('gpu_pressure_after')
        return raw
    native._http_transport=checked
    try:
        result=pilot.run_pilot(root/'pilot',live_authorization=args.authorization,
            model_digest=preparation['model_digest'],runtime_version=preparation['runtime_version'])
        print(json.dumps(dict(stop_reason=result['stop_reason'],requests=result['requests'])))
    finally:
        native._http_transport=original
        (root/'resource_checks.json').write_text(json.dumps(dict(inference_attempts=count,checks=checks),indent=2),encoding='utf-8')


if __name__=='__main__':main()
