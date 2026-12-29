"""Independent Compass inputs for the frozen Course concurrent shadow trial."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from time import time_ns
from types import FunctionType
from unittest.mock import patch


SCRIPT = Path(__file__).resolve()
HERE = SCRIPT.parent
BENCH = HERE.parent
LOCAL = BENCH.parent/'.local'
DEV = LOCAL/'py/python.exe'
PRIVATE = LOCAL/'course-blind-v2'
HELD = '7cb732587f0290a670a28978eb722fa95b98e2a324d2a4a96f4b7046c04e67fc'
REPAIRS = 'bb2a69f30e6403177be72a8435c1b2b30ba887ff006e7095e4871df744168f53'
VOICE = {
    'voice.onnx':'4b728cb782e535c3042df35a7f29c08a720e72ceb3ad681d5bc786db4011fadd',
    'voice.onnx.json':'f525573fbc96f2f8c07cb4a1299496bd1aee3b807c81a27f408a6a282310491f',
}
# SHA-256 of Git blobs at 16020a70570e5e4b92978623b5f02d4f6e823d91.
PINS = {
    'admission/parallel.py':'5288b383e53b6c77504f51ff97e54ab71f759e100e189640228a7e56fc454f5a',
    'admission/prefix.py':'14aebf5c9b81a8ae6b5b8b2d0118870ad6114cca72a88b74c495ea491c27e56f',
    'admission/prepare.py':'c76faa4a4a864c8a8d7b03b7b1d1d54304dd017aec7aea1c093df933e3ec2e6a',
    'actors/roles.py':'ae81dd6a32f54b705a3acb13a51dc1bba3a3372db398792a209e2f040ce1aeb2',
    'course/audio.py':'d000f8f6860b3fced6ee7c54b0b1a425d6ecc2e6f766579c122cd44e6afcb4d6',
    'course/direction.py':'040fdba5d64c6e85c823dfe5d350f9c2ebb01838f3e8a3a0c63e036cadb2066e',
    'course/teach_a.jsonl':'217f73451f33c2b6cc9ae363264b4bf4afca8408f98b76816f6e1ed49176d1ca',
    'course/teach_b.jsonl':'1f5dc1445725574ad8da1b7aa62fb731212fd9308536203589c5531ad57152cd',
    'course/avoid_a.jsonl':'41e7bac42aaffd1dc88cb41a5a606561628320e845ff9600d9343a307e2edbdf',
    'course/avoid_b.jsonl':'39b875a883290349c2029d21e40b2f21df7e62675ab345eee37b79ce92d3dd3b',
    'owed/ort.py':'9755772c923fe601a594343e5976d9b06b9e9fdedec807190abd2f51489c54a7',
    'revision/startup_trace.py':'bfb35f398098ac4f4a3cab131f5b42f7f52af791f0127759f64e437ee8cde7b9',
}


def digest(path, *, source=False):
    assert path.resolve(strict=True) == path
    raw = path.read_bytes()
    return sha256(raw.replace(b'\r\n',b'\n') if source else raw).hexdigest()


def sources():
    for path, pin in PINS.items():
        assert digest(BENCH/path,source=True) == pin, path
    return {p:digest(HERE/p,source=True) for p in ('check.py','audio.py','reservation.md','protocol.md')}


assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
sources()
sys.path.insert(0,str(BENCH/'admission'))
import parallel as experiment
from parallel import deck, p

assert experiment.HERE == BENCH/'admission' and Path(p.__file__).resolve() == BENCH/'admission/prefix.py'
assert deck.HERE == deck.d.HERE == BENCH/'course' and deck.d.roles.HERE == BENCH/'actors'
assert experiment.FLOOR == .5 and p.UI == 150 and deck.PIN == p.DECK


def schedule(folder):
    assert digest(folder/'held.jsonl') == HELD and digest(folder/'repairs.json') == REPAIRS
    raw = (folder/'held.jsonl').read_bytes()
    records = list(map(json.loads, raw.splitlines()))
    assert [r['key'] for r in records] == list(range(1,49))
    assert all(set(r) == {'key','kind','words'} for r in records)
    gold = {r['key']:r for r in records}
    repairs = json.loads((folder/'repairs.json').read_bytes())
    assert {str(i) for i in gold if gold[i]['kind'] == 'repair'} == repairs.keys()
    assert len(repairs) == 8 and set(repairs.values()) == set(p.OPS)
    # The unmodified Course sampler checks unique full turns and training overlap.
    with patch.object(deck,'HERE',folder), patch.object(deck,'PIN',HELD):
        order = list(deck.stimuli())
    assert len(order) == 80
    assert {(mode,key) for mode,key,*_ in order} == (
        {('whole',i) for i in gold} | {('split',i) for i,r in gold.items() if '|' in r['words']})
    assert Counter(row[5] for row in order) == {None:48,0:8,100:8,200:8,300:8}
    assert Counter(row[4] for row in order) == {.87:20,.94:20,1.04:20,1.12:20}
    rows = []
    for mode,key,kind,text,speed,pause in order:
        assert gold[key]['kind'] == kind and gold[key]['words'] == text
        rows.append(dict(mode=mode,key=key,kind=kind,speed=speed,pause=pause,pin=HELD,identity=p.GRAPH))
    return rows,gold


def overlap(gold):
    # Descriptive only. No changes to the inputs based on this measurement.
    familiar = {tuple(t.split()[:n]) for a in ('a','b') for t,n,_,_ in deck.d.samples(a) if n}
    initial = [p.words(row['words'].split('|')[0]) for row in gold.values() if '|' in row['words']]
    assert len(set(initial)) == len(initial) == 32
    return sum(s in familiar for s in initial)


def emit():
    assert Path(sys.executable).resolve() == DEV and sys.argv[1:] == []
    sys.addaudithook(deck.offline)
    schedule(HERE)
    assert all(digest(LOCAL/file) == pin for file,pin in VOICE.items())
    with patch.object(deck,'HERE',HERE), patch.object(deck,'PIN',HELD):
        deck.render()


def metadata(rows,gold):
    # The prior p.inputs checks a *different* ASR journal, including its
    # historical publication counts. The new data are checked in schedule
    # and validate. Keep the original .29 interpreter, graph and source checks.
    with patch.object(p,'inputs',lambda:(rows,gold)):
        checked, labels = experiment.metadata()
        assert checked is rows and labels is gold
    print('Compass held',HELD,'repairs',REPAIRS,'marked prefix overlap',overlap(gold),'/ 32',flush=True)


def frame_count(rows):
    return sum((r['bytes']+1279)//1280 for r in rows)


def runner(total):
    """Supply the exact frame total of this bank, preserving the equality assertion."""
    assert type(total) is int and total > 0
    original = experiment.run
    code = original.__code__
    assert code.co_consts.count(10920) == 1
    i = code.co_consts.index(10920)
    consts = code.co_consts[:i] + (total,) + code.co_consts[i+1:]
    bound = code.replace(co_consts=consts)
    assert bound.co_code == code.co_code
    assert bound.replace(co_consts=code.co_consts) == code
    return FunctionType(bound,original.__globals__,original.__name__)


def stamp():
    return dict(held=HELD,repairs=REPAIRS,voice=VOICE,seed=deck.SEED,source=sources(),
                frozen=PINS,installed=experiment.FILES,graph=p.GRAPH,floor=experiment.FLOOR,reserve_ms=p.UI)


def validate(data,plan):
    assert data['identity'] == stamp()
    rows = data['rows']
    assert len(rows) == len(plan) == 80
    for row, expected in zip(rows,plan,strict=True):
        assert set(row) == set(expected) | {'edge','ms','bytes','pcm'}
        assert all(row[k] == v for k,v in expected.items())
        size = row['bytes']
        assert type(size) is int and size > 0 and size%2 == 0 and row['ms'] == size/32
        assert re.fullmatch('[a-f0-9]{64}',row['pcm'])
        if row['mode'] == 'whole':
            assert row['edge'] is None
        else:
            assert 0 < row['edge'] < row['ms']-row['pause'] and (row['edge']*32)%2 == 0
    assert data['frames'] == frame_count(rows)
    return rows


def prepare(plan):
    import startup_trace as harness
    assert harness.APP == experiment.INSTALLED
    with harness.exclusive():
        result = subprocess.run([DEV,'-I','-B','-X','utf8',HERE/'audio.py'],
                                check=True,stdout=subprocess.PIPE,timeout=240,stdin=subprocess.DEVNULL,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        rows = []
        for raw,r in zip(result.stdout.splitlines(),plan,strict=True):
            mode,key,edge,digest_hex,body = json.loads(raw)
            pcm = b64decode(body,validate=True)
            assert mode == r['mode'] and key == r['key'] and sha256(pcm).hexdigest() == digest_hex
            if edge is not None:
                start, gap = int(edge*32),r['pause']*32
                assert pcm[start:start+gap] == bytes(gap)
            rows.append(dict(r,edge=edge,bytes=len(pcm),ms=len(pcm)/32,pcm=digest_hex))
        assert harness.descendants_clear()
    data = dict(identity=stamp(),rows=rows,frames=frame_count(rows))
    validate(data,plan)
    path = LOCAL/f'compass-bank-{time_ns()}.json'
    with path.open('x',encoding='utf8',newline='\n') as stream:
        print(json.dumps(data,ensure_ascii=False,indent=2),file=stream)
    print('bank',path,digest(path),'frames',data['frames'],flush=True)


def main(argv):
    mode,*args = argv
    assert mode in ('--static','--check','--prepare','--live') and len(args) == (2 if mode == '--live' else 0)
    sys.addaudithook(experiment.offline)
    experiment.check()
    if mode == '--static':
        assert Path(sys.executable).resolve() == DEV
        rows,gold = schedule(PRIVATE if not (HERE/'held.jsonl').exists() else HERE)
        old = p.read('bench/course/held.jsonl',p.DECK)
        earlier = {p.words(r['words'].replace('|',' ')) for r in old}
        assert earlier.isdisjoint(p.words(r['words'].replace('|',' ')) for r in gold.values())
        assert runner(12345).__code__.co_consts.count(12345) == 1
        print('Frozen code, metadata and schedule verified',len(gold),len(rows))
        return
    plan,gold = schedule(HERE)
    with patch.object(deck,'HERE',HERE), patch.object(deck,'PIN',HELD):
        if mode in ('--check','--prepare'):
            metadata(plan,gold)
            if mode == '--prepare':
                prepare(plan)
            return
        path = Path(args[0]).resolve(strict=True)
        assert path.parent == LOCAL and re.fullmatch(r'compass-bank-\d+\.json',path.name)
        assert digest(path) == args[1].lower()
        raw = path.read_bytes()
        assert sha256(raw).hexdigest() == args[1].lower()
        data = json.loads(raw)
        rows = validate(data,plan)
        metadata(rows,gold)
        print('bank',path,args[1].lower(),'required_frames',data['frames'],flush=True)
        runner(data['frames'])(rows,gold)
        assert digest(path) == args[1].lower() and stamp() == data['identity']
        schedule(HERE)


if __name__ == '__main__':
    main(sys.argv[1:])
