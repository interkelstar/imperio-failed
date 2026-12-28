"""Reproduce the failed preflight and replace only the single rejected take."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
try:
    import runner
finally:
    sys.path.pop(0)
from runner import check, digest, sound, write

RESERVE = 'e503901d4df82f93de581111badeb14f154d5ef30720a766e44ef32301aff72c'
FIRST = HERE.parent/'evidence/acoustic'
CALIBRATION = FIRST/'selection.json'
FAILED = '4e0bbf17799804879345bc29f4c9ce945a916c347971c733bc0b255893b796d9'
SUBJECT = '99571e33b4fb8c56ec935b437c91e076105eebb4c496f3b42ea2b443db62c5f4'
KEY = 'q917'
SEEDS = range(728142, 728154)


def sources():
    return {f: digest(HERE/f) for f in ('continuation.py', 'protocol.md')}


def initial():
    check(digest(FIRST/'sound.json') == FAILED and not (FIRST/'receipts.jsonl').read_bytes()
          and digest(FIRST/'error.json') == '91ba1b0e2cd7f41db41c440cd289593348ac6b206eebe50407e91bcde00b51d2'
          and json.loads((FIRST/'inventory.json').read_bytes())['inventory'] == SUBJECT)
    original = json.loads((FIRST/'sound.json').read_bytes())
    check([k for k, row in original.items() if 'sha256' not in row] == [KEY])
    check(len(original) == 20 and original[KEY]['voice'] == 'a' and len(original[KEY]['attempts']) == 24)
    return original


def eligible(a):
    return a['chunks'] == 1 and 0 <= a['internal_ms'] <= 300


def decode(suite, voice, seed=None):
    rows = [(k, t['words'], t['rate']) for k, t in suite.TASKS.items()
            if t['voice'] == voice and (seed is None or k == KEY)]
    cmd = ([Path(sound.__file__), '--render', voice] if seed is None else
           [Path(__file__).resolve(), '--render', str(seed)])
    result = subprocess.run([sound.DEV, '-I', '-B', '-X', 'utf8', *cmd],
                            input=json.dumps(rows).encode(), capture_output=True, check=True,
                            timeout=160, creationflags=subprocess.CREATE_NO_WINDOW)
    rendered = json.loads(result.stdout)
    check(list(rendered) == [r[0] for r in rows])
    clips, metadata = {}, {}
    for key, (base64, attempts) in rendered.items():
        metadata[key] = dict(voice=voice, attempts=attempts)
        if not base64:
            check(len(attempts) == 24 and not any(map(eligible, attempts)))
            continue
        check(eligible(attempts[-1]) and not any(map(eligible, attempts[:-1])))
        clip = b64decode(base64, validate=True)
        check(sha256(clip).hexdigest() == attempts[-1]['sha256'])
        end = len(clip)/32
        padded = clip + bytes(-len(clip) % 1280)
        clips[key] = padded, end, end
        metadata[key].update(duration_ms=end, sha256=sha256(padded).hexdigest())
    return clips, metadata


def selection():
    original = initial()
    chosen = json.loads(CALIBRATION.read_bytes())
    check(chosen['sources'] == sources() and chosen['reference'] == FAILED
          and chosen['seal'] == RESERVE and chosen['inventory'] == SUBJECT)
    selected = None
    for index, row in enumerate(chosen['rounds']):
        check(selected is None and row['seed'] == SEEDS[index])
        info = row['clip']
        check(info['voice'] == 'a' and 0 < len(info['attempts']) <= 24)
        if 'sha256' in info:
            check(eligible(info['attempts'][-1]) and not any(map(eligible, info['attempts'][:-1])))
            selected = row
        else:
            check(len(info['attempts']) == 24 and not any(map(eligible, info['attempts'])))
    check(selected is not None, 'No qualifying take')
    return selected, {**original, KEY: selected['clip']}


def reproduce(suite, *, calibrate):
    clips, metadata = {}, {}
    for voice in ('a', 'b'):
        values, details = decode(suite, voice)
        clips.update(values)
        metadata.update(details)
    check(metadata == initial() and set(clips) == set(suite.TASKS)-{KEY}, 'Original PCM changed')
    if calibrate:
        rounds = []
        for seed in SEEDS:
            values, details = decode(suite, 'a', seed)
            rounds.append(dict(seed=seed, clip=details[KEY]))
            if KEY in values:
                break
        write(CALIBRATION, dict(sources=sources(), reference=FAILED, seal=RESERVE,
                                inventory=SUBJECT, rounds=rounds))
    else:
        selected, _ = selection()
        values, details = decode(suite, 'a', selected['seed'])
    _, expected = selection()
    clips.update(values)
    metadata.update(details)
    check(metadata == expected and set(clips) == set(suite.TASKS), 'Different selected audio')
    return clips, metadata


def synthesize(suite, output, write, check):
    pcm, info = reproduce(suite, calibrate=False)
    write(output/'sound.json', info)
    write(output/'continuation.json', dict(selection=digest(CALIBRATION), sources=sources()))
    return pcm, info


def main(args):
    check(sys.flags.isolated and sys.dont_write_bytecode and args)
    mode = args[0]
    suite = runner.verify(RESERVE)
    initial()
    if mode == '--check':
        return print('Original reservation and failure verified')
    if mode == '--render':
        seed = int(args[1])
        check(seed in SEEDS and Path(sys.executable).resolve() == sound.DEV)
        import onnxruntime as ort
        original_seed = ort.set_seed
        def reseed(value):
            check(value == 728141)
            original_seed(seed)
        with patch.object(ort, 'set_seed', reseed):
            sound.render('a')
        return
    if mode == '--prepare':
        check(Path(sys.executable).resolve() == sound.DEV and not CALIBRATION.exists())
        runner.exclusive()
        reproduce(suite, calibrate=True)
        runner.exclusive()
        selected, _ = selection()
        return print('Preserved 19, selected', selected['seed'], digest(CALIBRATION))
    _, expected = selection()
    if mode == '--audit':
        folder = Path(args[1])
        check(json.loads((folder/'sound.json').read_bytes()) == expected)
        check(json.loads((folder/'continuation.json').read_bytes())
              == dict(selection=digest(CALIBRATION), sources=sources()))
        return runner.main(args)
    check(mode in ('--trial', '--subject') and args[-2] == RESERVE and args[-3].lower() == SUBJECT)
    # Keep the original supervisor and trial. Route its child back here
    # solely to revalidate and supply the pre-registered synthetic takes.
    with patch.object(runner, '__file__', __file__), patch.object(sound, 'synthesize', synthesize):
        runner.main(args)


if __name__ == '__main__':
    main(sys.argv[1:])
