"""Private synthetic scenes, sealed references and a single offline TTS pass."""
from base64 import b64decode, b64encode
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[1]/'.local'
DEV = LOCAL/'py/python.exe'
SEAL = '3981dd69c1015c2f7efb0593c0a3b769af45809a94b8ae74994141b237142a33'
VOICE = {
    'voice.onnx': '4b728cb782e535c3042df35a7f29c08a720e72ceb3ad681d5bc786db4011fadd',
    'voice.onnx.json': 'f525573fbc96f2f8c07cb4a1299496bd1aee3b807c81a27f408a6a282310491f',
}
SEED = 941213
ROLES = dict(browser=('TabItem', 'SelectionItem'), controls=('CheckBox', 'Toggle'),
             list=('ListItem', 'SelectionItem'), outline=('TreeItem', 'ExpandCollapse'))
GROUPS = ('plain', 'compound', 'repair', 'negative')
FRAME = 1280


def check(ok, reason='Unexpected diagnostic input'):
    if not ok:
        raise RuntimeError(reason)


def digest(path):
    check(path.resolve(strict=True) == path)
    with path.open('rb') as f:
        return sha256_from_file(f)


def sha256_from_file(f):
    h = sha256()
    while block := f.read(2**20):
        h.update(block)
    return h.hexdigest()


def load():
    path = HERE/'held.jsonl'
    if not path.exists():
        path = LOCAL/'strata-01.jsonl'
    check(digest(path) == SEAL and SEAL in (HERE/'reservation.md').read_text('utf8'))
    raw = path.read_bytes()
    check(b'\r' not in raw and raw.endswith(b'\n'))
    rows = list(map(json.loads, raw.decode('utf8').splitlines()))
    check([d['id'] for d in rows] == list(range(1,25)))
    check(Counter(d['group'] for d in rows) == dict.fromkeys(GROUPS,6))
    check(Counter(d['gap'] for d in rows) == {None:12,0:3,100:3,200:3,300:3})
    check(Counter(d['scale'] for d in rows) == dict.fromkeys((.87,.94,1.04,1.12),6))
    check(len({d['title'] for d in rows}) == len({' '.join(d['parts']) for d in rows}) == 24)
    check({d['kind'] for d in rows} == ROLES.keys())
    deck = {}
    for d in rows:
        split = d['gap'] is not None
        check(set(d) == set('id group kind title labels state parts gap scale before expected'.split()))
        check(len(d['parts']) == 1+split and all(x.strip() == x and x for x in d['parts']))
        check(len(set(d['labels'])) == len(d['labels']) == len(d['state']) == 4)
        check(set(d['state']) == {0,1} and (d['kind'] not in ('browser','list') or sum(d['state']) == 1))
        check(len(d['expected']) == dict(plain=1,compound=2,repair=1,negative=0)[d['group']])
        check(len(d['before']) == int(split))
        if split and d['group'] == 'compound':
            check(d['before'] == d['expected'][:1])
        deck[d['kind'][0]+str(d['id']).zfill(2)] = d
    return deck


def context(kind):
    return 'Current interface: web browser with tabs and document.' if kind == 'browser' else kind


def scene(access, d, clock):
    kind = d['kind']
    browser = kind == 'browser'
    win = (access.Window(0,0,'chrome.exe','Chrome_WidgetWin_1') if browser else
           access.Window(0,0,'fixture.exe','Qt'))
    role, op = ROLES[kind]
    items = []
    for i, (name, state) in enumerate(zip(d['labels'], d['state'], strict=True)):
        box = (i*180,0,i*180+174,30) if browser else (10,40*i+6,300,40*i+38)
        flag = (dict(selected=bool(state)) if op == 'SelectionItem' else
                dict(toggle=state) if op == 'Toggle' else dict(expanded=state))
        items.append(access.Item((i+1,), role, name, box, True, True, frozenset({op}), **flag))
    if browser:
        name = d['labels'][d['state'].index(1)]
        items.append(access.Item((5,), 'Document', name, (0,40,720,540), True, True,
                                 frozenset({'Scroll'}), scroll=45., view=25.))
    return access.Scene(win, d['title'], tuple(items), clock())


def unpack(deck, bank):
    check(list(deck) == list(bank))
    waves, info = {}, {}
    for key, d in deck.items():
        parts = [b64decode(a, validate=True) for a in bank[key]]
        check(len(parts) == len(d['parts']) and all(320 <= len(a) < 32*30000 and len(a)%2 == 0
                                                   for a in parts))
        gap = d['gap']
        offset = None if gap is None else len(parts[0])/32 + gap
        raw = bytes((gap or 0)*32).join(parts)
        wave = raw + bytes(-len(raw)%FRAME)
        check(len(wave) == FRAME*ceil(len(raw)/FRAME))
        info[key] = dict(duration_ms=len(raw)/32, second_ms=offset,
                         sha256=sha256(wave).hexdigest(),
                         parts=[sha256(a).hexdigest() for a in parts])
        waves[key] = wave
    return waves, info


def offline(name,args):
    if name.startswith('socket.'):
        raise OSError('Offline synthesis')


def render():
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode
          and sys.argv[1:] == ['--render'] and Path(sys.executable).resolve() == DEV)
    sys.addaudithook(offline)
    deck = load()
    check(all(digest(LOCAL/file) == pin for file,pin in VOICE.items()))
    import audioop
    import onnxruntime as rt
    rt.disable_telemetry_events()
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    rt.set_seed(SEED)
    voice = PiperVoice.load(str(LOCAL/'voice.onnx'))
    bank = {}
    for key,d in deck.items():
        bank[key] = []
        for text in d['parts']:
            config = SynthesisConfig(length_scale=d['scale'])
            source = b''.join(c.audio_int16_bytes for c in voice.synthesize(text, config))
            pcm = audioop.ratecv(source,2,1,voice.config.sample_rate,16000,None)[0]
            voiced = [i for i in range(0,len(pcm),320) if audioop.rms(pcm[i:i+320],2)>100]
            check(voiced)
            part = pcm[voiced[0]:voiced[-1]+320]
            bank[key].append(b64encode(part).decode('ascii'))
    unpack(deck, bank)
    check(all(digest(LOCAL/file) == pin for file,pin in VOICE.items()))
    sys.stdout.buffer.write(json.dumps(bank).encode('ascii'))


if __name__ == '__main__':
    render()
