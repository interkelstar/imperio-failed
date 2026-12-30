"""Development only. Replay disclosed Drift visits without claiming installed evidence.

    .local/py/python.exe -I -B -X utf8 bench/drift_replay/working.py --check
    .local/py/python.exe -I -B -X utf8 bench/drift_replay/working.py --run --keys b2710 b2714 b2724

Use an exclusive local desktop and the same synthetic-test boundaries as replay29.
The supervisor prints the .local output directory. Use --audit DIRECTORY later.
"""
import argparse
import ast
from contextlib import contextmanager, ExitStack
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from types import ModuleType
from unittest.mock import patch


SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[2]
LOCAL, SRC = ROOT/'.local', ROOT/'src'
DEV = LOCAL/'py/python.exe'
sys.path.insert(0,str(SCRIPT.parent))
try:
    import replay29 as replay
finally:
    sys.path.pop(0)
from replay29 import base, drift, common, bank, service, tap, check, digest, read, write


def check_paths():
    check(Path(sys.executable).resolve() == DEV and sys.flags.isolated and sys.flags.utf8_mode
          and sys.dont_write_bytecode and sys.flags.optimize == 0)
    paths = [Path(p).resolve() for p in sys.path]
    check(SRC in paths and all(p == SRC or p == LOCAL/'aux' or p.is_relative_to(DEV.parent)
                               for p in paths), 'Unexpected development search path')


def sources():
    names = ('focus','imperio_desktop','raw','next_child','next_uia','next_audio','next_giga','next_relevance')
    paths = [p for p in SRC.glob('*.py') if p.stem.startswith('desk_') or p.stem in names]
    check(all(p.resolve(strict=True) == p for p in paths))
    return {p.name:digest(p) for p in paths}


def request(keys, backend):
    reference = replay.request(keys,backend)
    # This digest identifies the old stimulus source only.
    reference['original_package'] = reference.pop('inventory')
    return dict(reference, kind='development', installed=False, script=digest(SCRIPT),
                interpreter=digest(DEV), service=service.HASH, source=sources())


def identity(spec):
    key = sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
    return dict(kind='development',installed=False,inventory=key)


def components():
    """Load just the sealed fixture definitions verbatim, without its installed entry point."""
    path = base.MARINA/'score.py'
    seal = read(replay.STUDY/'seal.json')
    check(digest(replay.STUDY/'seal.json') == replay.SEAL
          and digest(path) == seal['shared'][path.relative_to(ROOT).as_posix()])
    names = {'Browser','temporary_profile','Record','Navigation'}
    definitions = [node for node in ast.parse(path.read_bytes(),str(path)).body
                   if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in names]
    check(len(definitions) == len(names) and {node.name for node in definitions} == names)
    return compile(ast.Module(body=definitions,type_ignores=[]),str(path),'exec')


def controller(spec):
    check_paths()
    check(sys.argv[1] == '--child' and 'controller' not in sys.modules)
    chrome = Path(os.environ['ProgramFiles'])/'Google/Chrome/Application/chrome.exe'
    check(digest(chrome) == '15462c6d9bfd83f047f47944637c605a0493e0dd973007d936a36678d6c001d4'
          and digest(chrome.parent/'159.0.8154.113/chrome.dll') ==
          'c573f213989e4ebe4528090ced8d92e2766324aebf94026682d246ab30de0c96')
    shared = ROOT/'bench/acceptance'
    sys.path.insert(0,str(shared))
    import controller as c
    from observer import oracle
    check(c.HERE == shared)
    c.app, c.initial = ROOT, c.source_files(ROOT)
    c.PAGES, c.LAYERS, c.PATHS = {}, {}, {}
    check(c.initial == spec['source'] and c.verify_imports(), 'Unexpected desktop imports')
    import desk_engine
    from imperio_desktop import Host
    check(desk_engine.SERVER == ROOT/service.SERVICE and hasattr(Host,'delivery') and c.verify_imports())
    h = ModuleType('drift_development_fixture')
    vars(h).update(HERE=SCRIPT.parent, APP=ROOT, BROWSERS={'Chrome':chrome}, c=c, oracle=oracle,
                   contextmanager=contextmanager, os=os, re=re, Path=Path, replace=replace, patch=patch,
                   time=time, threading=threading, subprocess=subprocess, tempfile=tempfile, pages=None)
    exec(components(), vars(h))
    return h


def observe_delivery(h):
    class Observed(h.Navigation):
        def sample(self, record):
            finished = super().sample(record)
            state = self.host.delivery
            check(state in (None,'pending','shown','failed','cancelled'))
            elapsed, visible, equal, scoped, focus = record.panel[-1]
            frame = bool(visible and equal and scoped and focus)
            pending = self.host.pending_display is not None
            sample = [round(record.now()-record.retired,2),state,frame,pending]
            if not record.delivery or record.delivery[-1][1:] != sample[1:] or finished:
                record.delivery.append(sample)
            return finished
    h.Navigation = Observed


def delivered(result, samples):
    if not samples or samples[-1][0] < 900:
        return False
    if result['role'] == 'show':
        return samples[-1][1:] == ['shown',True,False]
    return result['role'] == 'end' and all(s[1:] == [None,False,False] for s in samples)


def inspect(engine, records):
    # The original service identity guard uses runner.APP solely as the binary root.
    check(service.runner is base)
    with patch.object(base,'APP',ROOT):
        service.inspect_service(engine, records)


def verify_binary():
    binary = ROOT/service.SERVICE
    check(binary.resolve(strict=True) == binary and digest(binary) == service.HASH,
          'Expected the original signed service')


def child(output, suite, original, spec):
    check(read(output/'request.json') == spec and read(output/'inventory.json') == identity(spec))
    verify_binary()
    h = controller(spec)
    cases = {case.key:case for case in suite.configure(h)}
    observe_delivery(h)
    Browser, Record = base.measured.observer(h,suite)
    ledger = output/'receipts.jsonl'
    meta = dict(spec,services=[])
    with h.c.trial_owner(), ExitStack() as stack, ledger.open('x',encoding='utf8',newline='\n') as stream:
        inspect(None,meta['services'])
        pcm, clips = bank.make(suite,replay.SEAL,write,False)
        check(clips == read(replay.ARCHIVE/'sound.json') and digest(bank.BANK) == replay.BANK)
        for key,row in original.items():
            check(sha256(pcm[key][0]).hexdigest() == row['pcm_sha256'] == clips[key]['sha256'])
        inspect(None,meta['services'])
        runner = replay.navigation(h,stack,spec['requested'],output)
        engine = runner.engine
        inspect(engine,meta['services'])
        meta.update(actual=engine.backend,model=engine.model)
        write(output/'startup.json', meta)
        for index,key in enumerate(spec['keys']):
            with base.fixture(h,suite,Browser,None,output,key) as (target,checksums):
                inspect(engine,meta['services'])
                check(checksums == original[key]['checksums'] and runner.host.pool.engine is engine
                      and engine.backend == meta['actual'] and h.c.verify_imports())
                target.fact = suite.fixture(key)['topic']
                record = Record(cases[key],target,pcm[key])
                record.delivery = []
                row,timing = replay.measure(runner,record,output)
                result = replay.compact(suite,key,row,original[key])
                shown = any(sample[1] == 'shown' for sample in record.delivery)
                result.update(observer_ok=result['ok'],shown=shown,delivery=record.delivery,
                              delivery_ok=delivered(result,record.delivery))
                result['ok'] &= result['delivery_ok']
                receipt = dict(index=index,key=key,pcm=row['pcm_sha256'],html=checksums,
                               gesture=original[key]['gesture'],chord=row['chord'],result=result,timing=timing)
                stream.write(json.dumps(receipt)+'\n')
                stream.flush()
                inspect(engine,meta['services'])
                runner.host.panel.interrupt()
    inspect(None,meta['services'])
    check(h.c.verify_imports() and request(spec['keys'],spec['requested']) == spec)
    verify_binary()
    replay.baseline()
    write(output/'tap.json',dict(adapter=digest(Path(tap.__file__)),bank=replay.BANK,taps=suite.taps))
    meta.update(complete=True,sha256=digest(ledger),loading=digest(output/'loading.json'),
                callbacks=digest(output/'tap.json'))
    write(output/'manifest.json',meta)


def audit(output,suite,original):
    spec = read(output/'request.json')
    meta = read(output/'manifest.json')
    receipt = output/'receipts.jsonl'
    inventory = identity(spec)
    reference = replay.request(spec['keys'],spec['requested'])
    reference['original_package'] = reference.pop('inventory')
    check(meta['complete'] and meta['kind'] == 'development' and meta['installed'] is False
          and all(meta[k] == v for k,v in spec.items()) and all(spec[k] == v for k,v in reference.items())
          and spec['service'] == service.HASH and read(output/'inventory.json') == inventory
          and meta['sha256'] == digest(receipt) and meta['callbacks'] == digest(output/'tap.json')
          and meta['loading'] == digest(output/'loading.json') and spec['script'] == digest(SCRIPT))
    with patch.object(tap,'BANK',replay.BANK), patch.object(tap,'PACKAGE',inventory['inventory']):
        tap.audit(output,suite)
    rows = list(map(json.loads,receipt.read_bytes().splitlines()))
    check([r['key'] for r in rows] == spec['keys'] and all(test['passed'] for test in meta['services'])
          and [t['phase'] for t in meta['services']] == ['empty']*2 + ['owned']*(1+2*len(rows)) + ['empty'])
    print('DEVELOPMENT index key backend same_final observer_ok shown delivery_ok ok changed sent age_ms sites')
    for index,row in enumerate(rows):
        baseline = original[row['key']]
        result,timing = row['result'],row['timing']
        check(index == row['index'] and row['pcm'] == baseline['pcm_sha256']
              and row['html'] == baseline['checksums'] and row['gesture'] == baseline['gesture']
              and result['role'] == baseline['role'] and result['speech_end'] == baseline['speech_end'])
        check(result['observer_ok'] == bool(result['base_ok'] and result['role_proof'])
              and result['delivery_ok'] == delivered(result,result['delivery'])
              and result['shown'] == any(sample[1] == 'shown' for sample in result['delivery'])
              and result['ok'] == bool(result['observer_ok'] and result['delivery_ok']))
        events = timing['events']
        sites = [e['sites'] for e in events if e['op'] == 'refusal']
        print('dev',index,row['key'],meta['actual'],result['final_matches_baseline'],result['observer_ok'],
              result['shown'],result['delivery_ok'],result['ok'],result['changed_message'],
              result['sent'],result['peak_age_ms'],sites)
        check('profile_error' not in timing and 'analysis_error' not in timing
              and not any(e.get('probe_error') for e in events) and any(e['op']=='snapshot' for e in events)
              and (not result['sent'] or timing['profiles']), 'Incomplete instrumentation')


def supervise(spec,flags,suite,original):
    inspect(None,[])
    verify_binary()
    output = Path(tempfile.mkdtemp(dir=LOCAL,prefix='drift-dev-'))
    print('Development only',output,flush=True)
    write(output/'request.json',spec)
    write(output/'inventory.json',identity(spec))
    process = subprocess.Popen([DEV,'-I','-B','-X','utf8','-X',f'pycache_prefix={output}/cache',
                                SCRIPT,'--child',output,*flags],cwd=output,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        process.wait(timeout=350+75*len(spec['keys']))
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(10)
        inspect(None,[])
        check(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    if process.returncode:
        if (output/'error.json').is_file():
            print(read(output/'error.json'))
        raise RuntimeError(f'Development replay exited {process.returncode}')
    check(read(output/'request.json') == spec == request(spec['keys'],spec['requested']))
    audit(output,suite,original)


def main(argv):
    check_paths()
    mode,*flags = argv
    check(mode in ('--check','--run','--child','--audit'))
    suite,original = replay.baseline()
    parser = argparse.ArgumentParser(description=__doc__)
    if mode in ('--child','--audit'):
        parser.add_argument('output',type=Path)
    if mode != '--audit':
        parser.add_argument('--backend',default='auto',choices=('auto','cpu','vulkan'))
        parser.add_argument('--keys',nargs='+',choices=replay.CASES,default=list(replay.CASES))
    args = parser.parse_args(flags)
    if mode in ('--child','--audit'):
        output = args.output.resolve(strict=True)
        check(output.parent == LOCAL and re.fullmatch('drift-dev-[a-z0-9_]+',output.name))
        if mode == '--audit':
            return audit(output,suite,original)
    spec = request(args.keys,args.backend)
    components()
    if mode == '--check':
        show = dict(role='show')
        check(not delivered(show,[[901,'pending',True,True]]) and not delivered(show,[[910,'shown',False,False]])
              and not delivered(show,[[840,'shown',True,False]]) and delivered(show,[[901,'shown',True,False]])
              and delivered(dict(role='end'),[[901,None,False,False]]))
        print('Development metadata and fixture syntax verified',len(spec['source']),spec['keys'])
        return
    if mode == '--run':
        return supervise(spec,flags,suite,original)
    try:
        child(output,suite,original,spec)
    except Exception as exc:
        frames = [(Path(f.filename).name,f.lineno) for f in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json',[type(exc).__name__,frames])
        raise SystemExit(1)


if __name__ == '__main__':
    with patch.object(common,'version',drift.version), patch.object(bank,'BANK',replay.STUDY/'audio.json'):
        main(sys.argv[1:])
