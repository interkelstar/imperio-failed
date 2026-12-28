"""Verify the official signed version against the same local HTTP interface."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter as clock
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_pool import api, watch, psutil, Subject, emit, trial, tasks, ms
from dispatch_batch import owner
import desk_engine
from desk_engine import _environment

LAB=HERE.parents[1]/'.local/engine-lab'
APP=LAB.parent/'signed-runtime/llama-b13219.exe'
EXPECTED='4ba77989e44a6d80b0730e4b2a9289013f5a3d34959afb3f3cddc2e2a8624d7f'


def installed():
    assert sha256(APP.read_bytes()).hexdigest()==EXPECTED
    command = subprocess.run([str(APP),'serve','--offline','--list-devices'],
                             env=_environment('no-network'),cwd=APP.parent,
                             creationflags=subprocess.CREATE_NO_WINDOW,
                             capture_output=True,timeout=12,check=True)
    print(command.stdout.decode('utf8').strip(),flush=True)
    assert b'Vulkan0: AMD Radeon(TM) 840M Graphics' in command.stdout


def exercise(mode,method):
    reference=(LAB/'pool-799523885.jsonl').read_bytes()
    assert sha256(reference).hexdigest()=='bb8c6434e99d3426c0043a408e07a8f5731d245c01e8cbdfd97d67ea95373d14'
    controls={r['i']:r for r in map(json.loads,reference.splitlines()) if r['index']==0 and 'i' in r}
    start=subprocess.Popen
    def launch(args,**kw):
        assert '--offline' in args and '--log-disable' in args and '--no-webui' in args
        assert args[args.index('--host')+1]=='127.0.0.1' and kw['env']['LLAMA_API_KEY']
        assert args[args.index('--model')+1].endswith('00001-of-00004.gguf')
        assert kw['creationflags']==subprocess.CREATE_NO_WINDOW
        if method=='trial':
            assert Path(args[0]).name=='llama-server.exe'
            args=[str(APP),'serve',*args[1:]]
            kw['cwd']=APP.parent
        else:
            assert args[1]=='serve' and sha256(Path(args[0]).read_bytes()).hexdigest()==EXPECTED
        return start(args,**kw)
    out=LAB/f'signed-{int(1000*clock())}.jsonl'
    print(out,flush=True)
    t=clock()
    different=[]
    stats={}
    with patch.object(subprocess,'Popen',launch), Subject('runtime') as e, \
            watch(e,stats), out.open('x') as file:
        elapsed=ms(t)
        proc=psutil.Process(e.proc.pid)
        assert e.backend=='vulkan' and proc.ppid()==psutil.Process().pid
        assert sha256(Path(proc.exe()).read_bytes()).hexdigest()==EXPECTED
        t=clock()
        e.prime(api.PRIME)
        warm=ms(t)
        slots=[r['n_ctx'] for r in e._post('GET','/slots')]
        assert len(slots)==15 and min(slots)>=4096
        print('loaded',elapsed,'prime',warm,flush=True)
        emit(file,load=elapsed,prime=warm,slots=slots,sha256=EXPECTED)
        for i,(tag,data) in enumerate(tasks()):
            row=trial(e,tag,data)
            assert [r['digest'] for r in row['calls']]==[r['digest'] for r in controls[i]['calls']]
            changed=[j for j,(a,b) in enumerate(zip(row['calls'],controls[i]['calls'],strict=True))
                     if a['answer']!=b['answer']]
            if changed:
                different.append([i,changed])
            assert not e._used and not e._screen and not proc.net_connections('udp')
            emit(file,i=i,changed=changed,**row)
            print(i,tag,changed,row['active'],row['reset'],flush=True)
            if mode=='smoke' and i==1:
                break
    assert e.proc.poll() is not None
    print(stats,'differences',different,flush=True)
    assert stats['samples'] and not stats['unexpected'] and any(stats['engines'].values())
    if different:
        raise SystemExit(2)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    action,method=sys.argv[1:]
    assert action in ('devices','smoke','full') and method in ('trial','runtime')
    if method=='runtime':
        APP=desk_engine.SERVER
    assert Path(desk_engine.__file__).resolve().parent==Path(sys.executable).resolve().parents[2]/'src'
    with owner():
        installed()
        if action!='devices':
            exercise(action,method)
