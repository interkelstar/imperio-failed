"""Verify the runtime's compact KV allocation without the desktop or 50-call workload."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter as clock
from types import SimpleNamespace
from unittest.mock import patch

import desk_engine as engine
import psutil
import win32api
from win32event import CreateMutex

sys.path.insert(0, str(Path(__file__).resolve().parent))
from memory import APP, EXPECTED, LAB, MODEL, ROOT, WEIGHTS, WINDOW, Observer, digest, edge
from compare import watch


@contextmanager
def owner():
    mutex = CreateMutex(None, False, r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError() == 183 or any(
                p.info['name'].lower() in ('llama-server.exe','llama-app.exe','flm.exe','imperio.exe')
                for p in psutil.process_iter(['name']) if p.info['name']):
            raise RuntimeError('Another active host')
        yield
    finally:
        mutex.Close()


def verify(args, kw):
    # Inspect the real request. Do not repair flags or alter the context policy.
    assert args[:2] == [str(APP), 'serve']
    for flag in ('--offline', '--log-disable', '--no-webui', '--no-agent', '--no-mmproj',
                 '--no-cache-idle-slots', '--no-context-shift', '--kv-unified', '--swa-full'):
        assert args.count(flag) == 1
    for flag, value in {'--model': str(MODEL/engine.MODELS['e4']), '--host': '127.0.0.1',
                        '--parallel': '15', '--ctx-size': '14336', '--ubatch-size': '128',
                        '--kv-unified-per-slot': '4096', '--cache-ram': '0', '--fit': 'off',
                        '--device': 'Vulkan0', '--gpu-layers': 'all'}.items():
        assert args.count(flag) == 1 and args[args.index(flag)+1] == value, flag
    assert not set(args).intersection(('--cache-type-k','--cache-type-v','--override-tensor'))
    assert kw['creationflags'] == subprocess.CREATE_NO_WINDOW and kw['cwd'] == APP.parent
    assert kw['env']['LLAMA_API_KEY'] and kw['env']['HF_HUB_OFFLINE'] == '1'
    assert all(kw[s] == subprocess.DEVNULL for s in ('stdin','stdout','stderr'))


def lightweight():
    assert not any(name.split('.')[0] in ('numpy', 'comtypes', 'desk_access', 'desk_session',
                                          'next_audio', 'next_relevance', 'onnxruntime', 'PySide6')
                   for name in sys.modules)


def exercise():
    # Only public strings are needed. Do not import Order or the UIA stack.
    import desk_intent as api
    lightweight()
    assert engine.SERVER == APP and digest(APP) == EXPECTED
    for i, expected in enumerate(WEIGHTS, start=1):
        assert digest(MODEL/f'gemma-4-E4B_q4_0-it-{i:05d}-of-00004.gguf') == expected

    path = Path(tempfile.mkdtemp(dir=LAB, prefix='memory-edge-'))
    print(path, flush=True)
    out = dict(app=EXPECTED, watch={}, calls=[], sources={
        f: digest(ROOT/'src'/f) for f in ('desk_engine.py', 'desk_intent.py')})
    popen = subprocess.Popen
    keep = engine.keep_child_local
    monitor = Observer()

    def launch(args, **kw):
        assert not monitor.proc
        verify(args, kw)
        kw['env'].update({k: str(path) for k in ('TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA')})
        monitor.port = int(args[args.index('--port')+1])
        return popen(args, **kw)

    class Observed(engine.Engine):
        def _post(self, method, path, body=None, timeout=5):
            result = super()._post(method, path, body, timeout)
            if path == '/completion' and isinstance(body['prompt'], list):
                timing = result['timings']
                row = dict(slot=result['id_slot'], prompt=timing['prompt_n'], cached=timing['cache_n'])
                out['calls'].append(row)
                print(row, flush=True)
            elif path == '/completion' and body['id_slot'] >= 2:
                timing = result['timings']
                assert timing['cache_n']+timing['prompt_n']+1 <= self._static[body['id_slot']]
            return result

    try:
        with patch.object(engine, 'keep_child_local', lambda p: monitor.own(p, keep)), \
                patch.object(subprocess, 'Popen', launch), Observed('vulkan') as e, \
                watch(e, out['watch']):
            assert e.backend == 'vulkan' and e.proc is monitor.proc and e.port == monitor.port
            out['load_ms'] = round((clock()-monitor.start)*1000)
            monitor.phase = 'prime'
            start = clock()
            e.prime(api.PRIME)
            out['prime_ms'] = round((clock()-start)*1000)
            out['slots'] = [r['n_ctx'] for r in e._post('GET','/slots')]
            assert out['slots'] == [WINDOW]*15 and not e._used and not e._screen
            e.base = e._reserved.copy()
            assert e.base == e._static
            assert set(e.base) == set(range(2, 15))
            assert min(e.base.values()) > 0 and max(e.base.values()) <= WINDOW
            assert sum(e.base.values()) <= engine.CHECK_BUDGET
            out['reserved'] = e.base
            lightweight()
            monitor.phase = 'edge'
            out['edge'] = edge(e)
            assert len(out['calls']) == 4
            lightweight()
            monitor.phase = 'close'
    finally:
        out['memory'] = monitor.finish()
        (path/'report.json').write_text(json.dumps(out, indent=2), encoding='utf8')
    assert monitor.samples and not monitor.failed
    assert out['watch']['samples'] and not out['watch']['unexpected'] and any(out['watch']['engines'].values())
    print('Verified both windows and public reset', out['edge'])


if __name__ == '__main__':
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
            and sys.argv[1:] == ['--live']):
        raise SystemExit('Use -I -B and --live with exclusive access')
    assert Path(engine.__file__).resolve() == ROOT/'src/desk_engine.py'
    assert engine.CONTEXT == WINDOW and engine.CHECK_BUDGET == 6144
    assert 'desk_actions' not in sys.modules and 'desk_intent' not in sys.modules
    with owner(), patch.dict(sys.modules, {'desk_actions': SimpleNamespace(Order=object)}):
        exercise()
