"""Natural-length, independently observed speech through the normal desktop pipeline."""
import argparse
from base64 import b64decode, b64encode
from contextlib import ExitStack
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time
from threading import Event, Thread

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SUITE = HERE.parent/'acceptance'
sys.path.insert(0, str(SUITE))
from cases import Case

TASKS = (
    Case('c01', ('Перейди на соседнюю вкладку справа', 'прокрути до конца'), ('right','end'), .97),
    Case('c02', ('На одну вкладку правее', 'и там немножко вниз'), ('right','down'), 1.06, 100),
    Case('c03', ('Покажи последнюю вкладку', 'а теперь обратно'), ('last','home'), 1., 200),
    Case('c04', ('Открой крайнюю справа', 'спустись в самый низ'), ('last','end'), 1.08, 300),
    Case('c05', ('Листни вниз и вернись к началу',), ('down','up'), .92),
    Case('c06', ('Чуть ниже', 'ещё чуть-чуть', 'стоп', 'теперь немного вверх'), ('down','up'), 1., 100),
    Case('c07', ('Покажи третью вкладку', 'ой, я про вторую'), ('right',), 1.03),
    Case('c08', ('Я бы не стал сейчас переходить на соседнюю вкладку',), (), .94),
    Case('c09', ('Переключись направо на одну вкладку и промотай её до самого низа',),
         ('right','end'), 1.),
    Case('c10', ('В самый конец страницы', 'а теперь на следующую вкладку'), ('end','right'), 1., 200),
)


def digest(root):
    import controller
    payloads = {**controller.source_files(root)}
    for path in (*SUITE.glob('*.py'), Path(__file__)):
        payloads[str(path.relative_to(ROOT))] = sha256(path.read_bytes()).hexdigest()
    return sha256(json.dumps(payloads, sort_keys=True).encode()).hexdigest()


class Observer:
    """Independent sampling of scroll position. Does not change the original scorer."""
    def __init__(self, record, fixture):
        self.record, self.fixture = record, fixture
        self.stop, self.trace = Event(), []
        self.worker = Thread(target=self.watch)
        self.worker.start()

    def watch(self):
        import comtypes
        from observer import oracle
        comtypes.CoInitializeEx(0)
        try:
            while not self.stop.wait(.024) and self.fixture.focused():
                try:
                    state = oracle(self.fixture)
                except Exception:
                    continue
                if state.percent is not None and getattr(self.record,'t0',0):
                    pair = (state.selected, round(state.percent, 3))
                    if not self.trace or pair != self.trace[-1][1]:
                        self.trace.append((self.record.now(), pair))
        finally:
            comtypes.CoUninitialize()

    def close(self):
        self.stop.set()
        self.worker.join(3)
        if self.worker.is_alive():
            raise RuntimeError('Scroll observer stalled')


def run(root, seed, subset, sample=False):
    import controller
    import desk_session
    assert Path(desk_session.__file__).resolve() == root/'src/desk_session.py'
    before = digest(root)
    file = ROOT/'.local/independent'/f'continuous-{time.time_ns()}.jsonl'
    file.parent.mkdir(exist_ok=True, parents=True)
    print(file, before, flush=True)
    with controller.trial_owner(), ExitStack() as stack:
        raw = subprocess.check_output([ROOT/'.local/py/python.exe', '-I', '-B', '-X', 'utf8',
                                       __file__, '--generate'], timeout=90)
        rendered = json.loads(raw)
        subject = controller.Direct(stack, True)
        ok = early = count = 0
        for offset, task in enumerate(TASKS):
            if subset and task.key not in subset:
                continue
            with controller.fixture('b', seed+offset) as fixture:
                route = tuple(dict(right=fixture.order[1], last=fixture.order[-1]).get(v,v)
                              for v in task.transitions)
                case = replace(task, transitions=route)
                audio, first, end = rendered[task.key]
                record = controller.Record(case, fixture, (b64decode(audio,validate=True),first,end))
                probe = Observer(record, fixture) if sample else None
                try:
                    result, _ = subject.run(record, None)
                finally:
                    if probe:
                        probe.close()
                if probe:
                    result['accessibility_samples'] = probe.trace
                    print('independent scroll', probe.trace, flush=True)
                if result.get('kind') == 'scope':
                    raise RuntimeError('Observation interrupted')
                # A return to the start differs from a small upwards nudge.
                # Caption samples and number of successful dispatches must both agree.
                if task.key in ('c05','c06'):
                    after = result['after']
                    expected = 2 if task.key == 'c05' else 3
                    direction = (after['y'] == 0 if task.key == 'c05' else
                                 0 < after['y'] < max(row[1][1] for row in result['independent']))
                    result['ok'] = bool(direction and tuple(result['route']) == route
                        and len(result['sent']) == expected and result['deliberate']
                        and not result['blocked'] and result['full_audio']
                        and not result['timeout'] and not result['faults'])
                count += 1
                ok += result['ok']
                early += bool(result['ok'] and result['early'])
                row = dict(case=asdict(case), seed=seed+offset, source=before, **result)
                with file.open('a', encoding='utf8') as f:
                    print(json.dumps(row, ensure_ascii=False),file=f)
                print(task.key, result['ok'], result['route'], result['message'], result['early'],
                      result['first_visible_ms'], result['last_visible_ms'], flush=True)
    if before != digest(root):
        raise RuntimeError('Runtime or harness changed')
    print('Passed',ok,'of',count,'early',early,sha256(file.read_bytes()).hexdigest())
    return ok == count


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--app', type=Path, default=ROOT)
    parser.add_argument('--generate', action='store_true')
    parser.add_argument('--observe-scroll', action='store_true')
    parser.add_argument('--seed', type=int, default=260158)
    parser.add_argument('--cases', nargs='+',choices=[t.key for t in TASKS])
    args = parser.parse_args()
    if args.generate:
        import stimulus
        stimulus.CASES = TASKS
        print(json.dumps({key: (b64encode(pcm).decode(), first, end) for key,(pcm,first,end)
                          in stimulus.build_audio().items()}))
    else:
        root = args.app.resolve(strict=True)
        py = root/'.local/py/python.exe'
        if Path(sys.executable).resolve() != py:
            raise SystemExit(subprocess.call([py, '-I', '-B', '-X', 'utf8', '-X', 'faulthandler',
                                              __file__, *sys.argv[1:]], timeout=720))
        if not sys.flags.isolated or not sys.dont_write_bytecode:
            raise RuntimeError('Use the private interpreter with -I -B')
        raise SystemExit(0 if run(root, args.seed, args.cases, args.observe_scroll) else 1)
