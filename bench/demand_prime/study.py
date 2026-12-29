"""Pinned public inputs and the only in-memory candidate change."""
import ast
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
BASE = 'd4e3dcd1a7ec3aa44ed49147e1165ef0a8573ad5'
PINS = {
    'src/desk_engine.py': '0855df85f1e9ec0f8428681a1ce8e33618c30ecdebdddd80775a9bffb30900d1',
    'src/desk_intent.py': 'e10ec7381e7cfc1e6ccf637bfe589bbb313b74bd039d5508970980ff4984be22',
    'src/desk_actions.py': '0d82ffaba3daed0bb5d2101431aa44215a552674bbb3f400a22a57a38441d238',
    'src/desk_ground.py': 'ea7efa5d96f468265ef2f32060680c2d62636a69701c085f3488ae3335e2b8dd',
    'src/desk_session.py': '969b80cf204f716f4d5c3da18ff9d181c8525fb4316682d072efc5682262aafe',
    'src/next_child.py': '0a7f620155d2aadd402e432d0249a3eb22e346bdd22c3363b8bc257e9b3b61f6',
    'bench/residency/workload.py': 'e120186be7ec168dbbd4df0be8e58dbd3ed0f1d0526f0552d4bb171dc0aa8d4b',
    'bench/engine/transport.py': 'bf088e5b12706426c0f83579acc3fb7d2cc756119f93a519175385a39028f265',
    'bench/engine/transport_summary.py': '29144e5b8e7042e795330ac1ae20ae2099699676efeebc431963254f31ddcc7b',
    'bench/engine/compare.py': 'b6d1db4bad3ba4add16507dae4b25d7d33a000fa691ecf74fa26f991d7d78b1c',
    'bench/engine/memory.py': '76b4804b62a079f948ac20c4b789cab814c3df03ca5ffb611bfdf129ce276440',
    'bench/engine/memory_edge.py': 'b05a369b6738f11e909a2d4b3125742f739c3a4ba38d4b389e64bc9fc02d05d2',
    'bench/engine/slot_pool.py': '1385ccec019c8ff7958186e47b7708ecf124adfdccc4cfc7901f3d8d5c5326ae',
    'bench/engine/reading_cases.py': 'dbc72cd68b34eba51f6dd06bdd94bb0a0b3fe14ccd06eacaca1266e0003e646d',
}
SIGNED = '04dc2237da1cc6a1dfb707f4a92e0d455737edf760acd0f89dfcbaf13d7b6112'
SCHEDULE = '72fd8479e85e9a8152b6e397cbdf44ce1d3b8e31c798e97b7488fd9fff46bdcd'


def pin(name):
    p = ROOT/name
    assert p.resolve(strict=True) == p
    data = p.read_bytes().replace(b'\r\n', b'\n')
    assert sha256(data).hexdigest() == PINS[name], name
    return data.decode('utf8')


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def candidate(engine):
    name = 'src/desk_engine.py'
    assert Path(engine.__file__).resolve() == ROOT/name
    base = pin(name)
    line = '            reset = self._checks if self._uncertain or prefix != self._public else self._used'
    assert base.count(line) == 1
    new = base.replace(line, line+'''
            if (self.backend == 'vulkan' and self._pristine and prefix is PRIME
                    and self._baseline is None and not self._public and not self._epoch
                    and not self._uncertain and not self._screen and not self._changed
                    and self._used == set(self._checks) and self.proc is not None
                    and self.proc.poll() is None and set(self._checks) == set(range(3, 15))):
                from desk_intent import WITHDRAWAL
                if self._checks[5] == WITHDRAWAL:
                    reset = (5,)''')
    cls, = [n for n in ast.parse(new).body if isinstance(n, ast.ClassDef) and n.name == 'Engine']
    method, = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '_restore']
    scope = {}
    exec(compile(ast.Module(body=[method], type_ignores=[]), '<first public prime>', 'exec'),
         vars(engine), scope)
    return scope['_restore'], ''.join(unified_diff(base.splitlines(True),new.splitlines(True),
                                                    'a/'+name,'b/'+name))


def function(source, name, **scope):
    # Avoid importing the UI, recognition, CPU encoders and desktop controller.
    node, = [n for n in ast.parse(pin(source)).body if isinstance(n,ast.FunctionDef) and n.name == name]
    exec(compile(ast.Module(body=[node],type_ignores=[]),source,'exec'),scope)
    return scope[name]


def signed(t):
    path = t.LAB/'signed-804824359.jsonl'
    assert path.resolve(strict=True)==path
    data = path.read_bytes()
    assert sha256(data).hexdigest() == SIGNED
    start, *refs = map(json.loads,data.splitlines())
    assert start['sha256']==t.EXPECTED and start['slots']==[4096]*15
    assert [r['i'] for r in refs]==list(range(8)) and not any(r['changed'] for r in refs)
    assert sum(len(r['calls']) for r in refs)==50
    return [[(c['digest'],c['answer']) for c in r['calls']] for r in refs]


def recipes(t, api, w):
    """Freeze real prompt bodies before the first worker, including conditional calls."""
    def load(path, sha, n):
        source = path.relative_to(ROOT).as_posix()
        assert sha == PINS[source]
        tree = ast.parse(pin(source))
        rows = ast.literal_eval(tree.body[0].value)
        assert len(rows)==n==60
        return rows
    tasks = function('bench/engine/slot_pool.py','tasks',HERE=ROOT/'bench/engine',load=load)
    automatic_text = function('src/desk_session.py','automatic_text')
    result = []
    for i,(tag,data) in enumerate(tasks()):
        words = automatic_text(data[0])
        c = w.Capture()
        c.add('plan',api.plan,words,current=w.current,context=api.BROWSER,location='none',
              reply='["Wait"]')
        if tag=='action':
            c.add('attribution',api.attribution_conflict,words,w.current)
            c.add('withdrawal',api.withdrawal_conflict,words,w.current)
            c.add('visit_question',api.visit_question,words,w.current)
            c.add('position',api.visit_position,words,w.current,reply=next(iter(api.POSITION_STATES)))
        else:
            title,line = data[1:]
            # Keep both the visible-question and fallback calls in the two
            # interrogatives, matching the original signed worker's record.
            c.add('passive',api.passive_request,words,w.current,reply='B')
            c.add('evidence',api.requests_evidence,words,w.current)
            c.add('research',api.research_scope,words,w.current)
            c.add('byline',api.source_permits,words,title,w.current)
            c.add('line',api.line_permits,words,title,line,w.current)
            c.add('inquiry',api.inquiry_conflict,words,w.current)
        result.append(dict(key=f'{i}-{tag}',calls=c.calls))
    assert [len(r['calls']) for r in result] == [5,8,5,7,5,8,5,7]
    # Only public local records and the current pinned pure formatters. No
    # private timing replay, application imports or reserved task decks.
    with patch.dict(w.PINS,{k:v for k,v in PINS.items() if k.startswith('src/')}):
        visit, = [x for x in w.schedules(api) if x['key']=='b2717']
    assert len(visit['calls'])==13
    result.append(visit)
    c = w.Capture()
    c.add('visit_goal',api.visit_goal,t.CASES[1],w.current,reply=next(iter(api.DEMANDS)))
    result.append(dict(key='solo-goal',calls=c.calls))
    for label,idx,stage in [('cancel-send',0,'sent'),('next',1,None),
                            ('cancel-token',4,'first'),('following',5,None)]:
        c = w.Capture()
        c.add('source',api.scroll_here,t.CASES[idx],w.current)
        result.append(dict(key=label,calls=c.calls,cancel=stage))
    print('schedule',digest(result),flush=True)
    assert digest(result)==SCHEDULE
    return result
