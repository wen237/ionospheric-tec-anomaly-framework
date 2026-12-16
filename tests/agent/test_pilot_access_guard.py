"""Guard forms/negative cases and actual external script offline mode."""
import json
import ast
import os
from pathlib import Path
import subprocess
import sys
import pytest
from src.agent.pilot_access_guard import PilotFence,GPU_ARGUMENTS,verified_resource


@pytest.fixture
def fence(tmp_path):
    return PilotFence(tmp_path/'out',tmp_path/'fixture.json',[tmp_path/'code'],tmp_path/'NVIDIA'/'nvidia-smi.exe')


@pytest.mark.parametrize('missing',[False,True])
@pytest.mark.parametrize('form',['list','tuple','windows_string'])
def test_legitimate_event_forms(fence,missing,form):
    args=fence.argv if form=='list' else tuple(fence.argv) if form=='tuple' else fence.command_line
    fence('subprocess.Popen',(None if missing else str(fence.resource),args,None,None))


@pytest.mark.parametrize('bad',['basename','shell','other_exe','extra_flag','injection','null_argv','env','cwd','invalid_exe_type'])
def test_process_negative(fence,bad):
    exe=str(fence.resource);args=list(fence.argv);cwd=env=None
    if bad=='basename':exe=None;args=['nvidia-smi',*GPU_ARGUMENTS]
    if bad=='shell':exe='cmd.exe';args=['cmd.exe','/c',*args]
    if bad=='other_exe':exe=str(fence.root/'nvidia-smi.exe')
    if bad=='extra_flag':args+=['--filename=stolen.json']
    if bad=='injection':args=fence.command_line+' & calc.exe'
    if bad=='null_argv':args=None
    if bad=='env':env={'PATH':'untrusted'}
    if bad=='cwd':cwd=str(fence.root.parent)
    if bad=='invalid_exe_type':exe=12
    with pytest.raises(PermissionError):fence('subprocess.Popen',(exe,args,cwd,env))


@pytest.mark.parametrize('event',['os.system','os.exec','os.posix_spawn','os.spawn'])
def test_shell_denied(fence,event):
    with pytest.raises(PermissionError):fence(event,('cmd.exe',))


def test_files(fence):
    fence('open',(str(fence.fixture),'r',os.O_RDONLY))
    fence('open',(str(fence.root/'new.json'),'w',os.O_WRONLY|os.O_CREAT))
    with pytest.raises(PermissionError):fence('open',(str(fence.fixture),'w',os.O_WRONLY))
    with pytest.raises(PermissionError):fence('open',(str(fence.root.parent/'outputs/research.npy'),'r',os.O_RDONLY))
    with pytest.raises(PermissionError):fence('os.scandir',(str(fence.root.parent/'outputs'),))


@pytest.mark.parametrize('address',[('example.com',443),('127.0.0.1',11435),('::1',11434),'unix_socket'])
def test_network_denied(fence,address):
    with pytest.raises(PermissionError):fence('socket.connect',(None,address))


def test_loopback_and_dns(fence):
    fence('socket.connect',(None,('127.0.0.1',11434)))
    fence('socket.getaddrinfo',('127.0.0.1',11434,0,0,0))
    with pytest.raises(PermissionError):fence('socket.getaddrinfo',('example.com',443))
    with pytest.raises(PermissionError):fence('socket.sendto',(None,b'x',('example.com',443)))


def test_resource_hash_rejects_changed_executable(tmp_path):
    exe=tmp_path/'nvidia-smi.exe';exe.write_bytes(b'not a vendor executable')
    with pytest.raises(PermissionError,match='resource_identity_hash'):
        verified_resource(dict(path=str(exe),sha256='0'*64,signature_status='Valid',signer='CN=NVIDIA Corporation,'))


def test_actual_external_script_and_hook_resource_only(tmp_path):
    # The independently generated Windows signature/hash pin is an engineering
    # artifact, never a research input. This checks the real external entry point.
    pin=Path('local-artifacts/llm01c3b2c_guard_readiness_20261215/resource_pin.json')
    if not pin.exists():pytest.skip('Windows signed resource probe pin not available')
    completed=subprocess.run([sys.executable,'-B','-m','examples.run_synthetic_pilot_guard',
        '--artifacts',str(tmp_path/'actual_hook'),'--resource-pin',str(pin.resolve())],
        capture_output=True,text=True,timeout=30)
    assert completed.returncode==0,completed.stderr
    result=json.loads(completed.stdout)
    assert result['mode']=='offline_resource_only' and result['model_requests']==0
    assert result['gpu']['free_mib']>0
    assert not (tmp_path/'actual_hook/pilot').exists()


@pytest.mark.parametrize('text,stop',[
    ('runner --context-shift --keep 4',False),
    ('slot context shift, n_keep = 4',True),
    ('truncating input prompt',True),
    ('input was truncated',True),
    ('n_discard = 12',True)])
def test_external_script_actual_log_check(tmp_path,text,stop):
    import re
    source=Path('examples/run_synthetic_pilot_guard.py').read_text(encoding='utf-8')
    node=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=='check_log')
    log=tmp_path/'server.log';log.write_text(text,encoding='utf-8')
    namespace=dict(server_log=log,log_offset=0,re=re)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual-external-log-check>','exec'),namespace)
    if stop:
        with pytest.raises(ValueError,match='runtime_context_shift'):namespace['check_log']()
    else:namespace['check_log']()


def test_exact_engineering_log_read_only(tmp_path):
    log=tmp_path/'server.log'
    f=PilotFence(tmp_path/'out',tmp_path/'fixture.json',[tmp_path/'code'],tmp_path/'nvidia-smi.exe',readonly_files=[log])
    f('open',(str(log),'r',os.O_RDONLY))
    with pytest.raises(PermissionError):f('open',(str(log),'w',os.O_WRONLY))
    with pytest.raises(PermissionError):f('open',(str(tmp_path/'other.log'),'r',os.O_RDONLY))
