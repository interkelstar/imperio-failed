"""Compare simultaneous startup with a queued speech child. No gesture or device."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from threading import Event
from time import time_ns
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import startup_trace as obs


def overlapping(self, backend):
    """First boot only. Keep both services private until the encoders finish."""
    interrupt = Event()
    def cancelled():
        return self.quit.is_set() or interrupt.is_set()

    with ThreadPoolExecutor(2,thread_name_prefix='Concurrent load') as pool:
        pending = []
        try:
            pending.append(pool.submit(self._language, backend, cancelled))
            pending.append(pool.submit(runtime.Worker, cancelled=cancelled, desktop=True))
            self.retrieval = runtime.screen_models()
            if cancelled():
                raise InterruptedError
            self.worker = pending.pop().result()
            if cancelled():
                self.worker.close()
                self.worker = None
                raise InterruptedError
            self.status.put(('asr',''))
        except BaseException:
            interrupt.set()
            for future in pending:
                try:
                    orphan = future.result()
                except Exception:
                    continue
                orphan.close()
            raise
        self.engine = pending.pop().result()
        self.backend = backend


class Trace(obs.Trace):
    def install(self, stack, runtime):
        super().install(stack, runtime)
        init = runtime.Worker.__init__
        def span(s, **kw):
            with self.stage('decoder'):
                init(s, **kw)
        stack.enter_context(patch.object(runtime.Worker,'__init__',span))

    def log(self, event, **data):
        super().log(event, **data)
        if event == 'memory':
            self.has_minimum &= min(v for k,v in obs.memory().items() if k != 'limit') >= 256


def run(method):
    assert method in ('normal','parallel')
    assert obs.APP in (obs.ROOT, obs.INSTALLED)
    with obs.exclusive():
        begin = obs.memory()
        assert begin['headroom'] >= 8704 and begin['available'] >= 9500, begin
        global runtime
        import desk_resident as runtime
        path = obs.ROOT/'.local'/f'overlap-cold-{method}-{time_ns()}.jsonl'
        print(path.name, flush=True)
        assert Path(runtime.__file__).resolve().parent == obs.APP/'src'
        with path.open('x',encoding='utf8') as journal:
            trace = Trace(journal)
            trace.has_minimum = True
            trace.log('owner', installed=obs.APP == obs.INSTALLED, method=method,
                      source=sha256(Path(runtime.__file__).read_bytes()).hexdigest())
            impl = overlapping if method == 'parallel' else runtime.Resident._cold
            with patch.object(runtime.Resident, '_cold', impl):
                trace.run(runtime,'resident')
        analyze(path)
        # Do not repeat the load when headroom was marginal.
        assert trace.has_minimum, 'Insufficient margin'


def analyze(path):
    logs = list(map(json.loads,path.read_bytes().splitlines()))
    assert logs[-1]['event'] == 'closed' and logs[-1]['descendants_clear']
    assert not logs[-1]['external'] and not logs[-1]['sample_error']
    assert len(logs[-1]['codes']) == 2
    moments = {e['event']:e['ms'] for e in logs}
    samples = [e for e in logs if e['event']=='memory']
    print(logs[0]['method'],'decoder',moments['decoder_end'],'last prime',moments['prime_end'],
          'ready',moments['ready'],'max private',max(sum(p['private'] for p in e['usage'].values())
                                                     for e in samples),
          'min commit',min(e['headroom'] for e in logs),'min available',
          min(e['available'] for e in logs),'samples',len(samples), flush=True)


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    action, *rest = sys.argv[1:]
    if action == 'pair':
        assert not rest
        for method in ('normal','parallel','parallel','normal'):
            subprocess.run([sys.executable,'-I','-B','-X','utf8',__file__,method],
                           check=True,stdin=subprocess.DEVNULL,timeout=240)
    elif action == 'audit':
        for name in rest:
            analyze(Path(name))
    else:
        assert not rest
        run(action)
