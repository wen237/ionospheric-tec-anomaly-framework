"""Python audit fence for the external synthetic pilot, not an OS sandbox."""
import hashlib
import os
from pathlib import Path
import subprocess

GPU_ARGUMENTS = ('--query-gpu=memory.total,memory.used,memory.free,utilization.gpu',
                 '--format=csv,noheader,nounits')


def verified_resource(pin):
    path=Path(pin['path'])
    if not path.is_absolute() or path.name.lower()!='nvidia-smi.exe':
        raise PermissionError('resource_identity_path')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=pin['sha256'].lower():
        raise PermissionError('resource_identity_hash')
    publishers=('CN=NVIDIA Corporation,','CN=Microsoft Windows Hardware Compatibility Publisher,')
    if pin.get('signature_status')!='Valid' or not pin.get('signer','').startswith(publishers):
        raise PermissionError('resource_signature_unverified')
    return path.resolve()


class PilotFence:
    def __init__(self,artifact_root,fixture,code_roots,resource,readonly_files=()):
        self.root=Path(artifact_root).resolve();self.fixture=Path(fixture).resolve()
        self.code_roots=[Path(p).resolve() for p in code_roots]
        self.resource=Path(resource).resolve()
        self.readonly_files={Path(p).resolve() for p in readonly_files}
        self.argv=[str(self.resource),*GPU_ARGUMENTS]
        self.command_line=subprocess.list2cmdline(self.argv)

    def process(self,args):
        if len(args)!=4:raise PermissionError('process_event_shape')
        executable,command,cwd,env=args
        # Windows may report executable=None even for an absolute argv[0].
        # A missing executable never enables basename/PATH or shell resolution.
        if executable is not None:
            if not isinstance(executable,(str,bytes,os.PathLike)):
                raise PermissionError('process_executable_type')
            p=Path(os.fsdecode(executable))
            if not p.is_absolute() or p.resolve()!=self.resource:
                raise PermissionError('process_executable_denied')
        if isinstance(command,(list,tuple)):
            permitted=list(command)==self.argv
        elif type(command) is str:
            # Match Python's exact Windows quoting; do not parse shell strings.
            permitted=command==self.command_line
        else:permitted=False
        if not permitted:raise PermissionError('process_arguments_denied')
        if cwd is not None and Path(cwd).resolve()!=self.root:
            raise PermissionError('process_cwd_denied')
        if env is not None:raise PermissionError('process_environment_denied')

    def __call__(self,event,args):
        if event=='subprocess.Popen':self.process(args)
        if event in ('os.system','os.exec','os.posix_spawn','os.spawn'):
            raise PermissionError('process_execution_denied')
        if event=='open' and not isinstance(args[0],int):
            p=Path(os.fsdecode(args[0])).resolve();flags=args[2]
            if p.is_relative_to(self.root):return
            write=flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)
            code=p.suffix.lower() in ('.py','.pyc','.pyd','.dll') and any(p.is_relative_to(r) for r in self.code_roots)
            if not write and (p in (self.fixture,self.resource) or p in self.readonly_files or code):return
            raise PermissionError('pilot_file_access_denied')
        if event in ('os.listdir','os.scandir'):
            p=Path(os.fsdecode(args[0] or '.')).resolve()
            if not p.is_relative_to(self.root) and not any(p.is_relative_to(r) for r in self.code_roots):
                raise PermissionError('pilot_directory_access_denied')
        if event=='socket.connect':
            address=args[1]
            if not isinstance(address,tuple) or address[:2]!=('127.0.0.1',11434):
                raise PermissionError('nonlocal_network_forbidden')
        if event=='socket.getaddrinfo' and args[:2]!=('127.0.0.1',11434):
            raise PermissionError('network_resolution_denied')
        if event in ('socket.sendto','socket.bind'):
            raise PermissionError('network_operation_denied')


def gpu_query(resource,artifact_root):
    """Absolute verified application and fixed argv; never a shell or PATH search."""
    raw=subprocess.run([str(resource),*GPU_ARGUMENTS],executable=str(resource),cwd=str(artifact_root),
        capture_output=True,text=True,check=True,timeout=10,shell=False).stdout.strip()
    values=[int(x.strip()) for x in raw.split(',')]
    if len(values)!=4 or min(values)<0:raise ValueError('gpu_measurement_invalid')
    return dict(zip(('total_mib','used_mib','free_mib','utilization_percent'),values))
