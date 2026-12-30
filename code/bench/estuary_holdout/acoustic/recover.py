"""Reproduce the original acoustic diagnosis, then fill only rejected slots."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import traceback


HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
try:
    import run as controller
finally:
    sys.path.pop(0)
from run import (PYTHON, HOST, LOCAL, verified_seal, package, require, digest, write)

SEAL = '8cd79182a996f69e073104b430ec21613f64c840cab764be50735160639ea4b9'
DIAGNOSIS = 'd3bfd3b87f29d0b4ea313e53255a5dd90cc77dd3eedb97a9916307a6f15d17cb'
INITIAL = HERE/'evidence/preactivation'
SUMMARY = INITIAL/'acoustic.json'
DEV = LOCAL/'py/python.exe'
VOICES = {
    'original': (LOCAL/'voice.onnx',
                 '4b728cb782e535c3042df35a7f29c08a720e72ceb3ad681d5bc786db4011fadd',
                 'f525573fbc96f2f8c07cb4a1299496bd1aee3b807c81a27f408a6a282310491f'),
    'denis': (LOCAL/'voices/denis/ru_RU-denis-medium.onnx',
              '15fab56e11a097858ee115545d0f697fc2a316c41a291a5362349fb870411b0a',
              '831c860dac0b5073eaa81610a0a638ec23d90a6cf8e5f871b4485c2cec3767c8'),
}
ORDER = [(name, seed) for name, first in (('original', 670381), ('denis', 670381))
         for seed in range(first, 670385 if name == 'original' else 670384)]


def procedure():
    return {f: digest(HERE/'acoustic'/f) for f in ('recover.py', 'render.py', 'protocol.md')}


def diagnose():
    verified_seal(SEAL)
    require(digest(INITIAL/'diagnosis.json') == DIAGNOSIS, 'Different diagnostic receipt')
    return json.loads((INITIAL/'diagnosis.json').read_bytes())


def render(name, seed):
    voice, expected, config = VOICES[name]
    require(digest(voice) == expected and digest(voice.with_suffix('.onnx.json')) == config,
            'Unexpected local voice')
    cmd = [DEV, '-I', '-B', '-X', 'utf8', HERE/'acoustic/render.py', '--render', str(seed), voice]
    stream = subprocess.check_output(cmd, stderr=subprocess.PIPE, timeout=120,
                                     creationflags=subprocess.CREATE_NO_WINDOW)
    return {key: ((b64decode(b, validate=True), a, end), hashes)
            for key, (b, a, end, hashes) in json.loads(stream).items()}


def details(take):
    pcm, info = take
    return dict(info=info, sha256=sha256(pcm[0]).hexdigest())


def eligible(info):
    return len(info) == 1 and info[0]['chunks'] == 1 and 0 <= info[0]['longest_quiet_ms'] <= 300


def prepare():
    original = diagnose()
    selected, attempts, waves = {}, [], {}
    for index, (voice, seed) in enumerate(ORDER):
        takes = render(voice, seed)
        require(list(takes) == list(original), 'Different synthesis order')
        new = {key: details(take) for key, take in takes.items() if key not in selected}
        if not index:
            require(new == original, 'Original seed did not reproduce diagnosis')
        attempts.append(dict(voice=voice, seed=seed, pending=new))
        for key, value in new.items():
            if eligible(value['info']):
                selected[key] = index
                waves[key] = takes[key]
        if len(selected) == len(original):
            break
    summary = dict(seal=SEAL, sources=procedure(), attempts=attempts, selected=selected)
    write(SUMMARY, summary)
    require(len(waves) == len(original), 'No in-range replacement')
    print('Qualified', len(waves), 'rounds', len(attempts), 'replacements',
          [(key, ORDER[i]) for key, i in selected.items() if i], flush=True)


def verify_selection():
    original = diagnose()
    summary = json.loads(SUMMARY.read_bytes())
    require(summary['seal'] == SEAL and summary['sources'] == procedure(), 'Acoustic method changed')
    chosen = {}
    for i, round_ in enumerate(summary['attempts']):
        require((round_['voice'], round_['seed']) == ORDER[i]
                and list(round_['pending']) == [k for k in original if k not in chosen]
                and (i or round_['pending'] == original), 'Wrong round')
        for key, value in round_['pending'].items():
            if eligible(value['info']):
                chosen[key] = i
    require(chosen == summary['selected'] and set(chosen) == set(original), 'Wrong selection')
    return original, summary


def recover():
    original, summary = verify_selection()
    chosen = {}
    for i in sorted(set(summary['selected'].values())):
        takes = render(*ORDER[i])
        for key, index in summary['selected'].items():
            if i == index:
                require(details(takes[key]) == summary['attempts'][i]['pending'][key],
                        'Different padded audio')
                chosen[key] = takes[key]
    return {key: chosen[key] for key in original}


def crosscheck(folder):
    original, summary = verify_selection()
    rows = [json.loads(line) for line in (folder/'receipts.jsonl').read_bytes().splitlines()]
    require(list(original) == [r['case']['key'] for r in rows], 'Different trial order')
    for row in rows:
        key = row['case']['key']
        i = summary['selected'][key]
        receipt = summary['attempts'][i]['pending'][key]
        require(receipt == dict(info=row['clip_info'], sha256=row['planned_pcm'])
                and (row.get('kind') == 'dependency' or row['planned_pcm'] == row['pcm_sha256']),
                'Different trial audio')
    print('All planned PCM digests agree with calibration', len(rows))


def supervise(inventory, checksum):
    verify_selection()
    identity = package(inventory, checksum, full=True)
    output = Path(tempfile.mkdtemp(dir=LOCAL, prefix='estuary-trial-'))
    print(output, flush=True)
    write(output/'inventory.json', identity)
    cmd = [HOST, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--subject', output,
           inventory.resolve(), checksum, digest(SUMMARY)]
    child = subprocess.Popen(cmd, cwd=output)
    end = time.monotonic()+1200
    ledger = output/'receipts.jsonl'
    seen = 0
    try:
        while child.poll() is None:
            require(time.monotonic() < end, 'Controller timeout')
            if ledger.exists():
                for line in ledger.read_bytes().splitlines(keepends=True)[seen:]:
                    if line.endswith(b'\n'):
                        row = json.loads(line)
                        print(row['case']['key'], row.get('ok'), row.get('route'),
                              row.get('max_observation_gap_ms'), flush=True)
                        seen += 1
            time.sleep(.45)
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(10)
    if child.returncode:
        if (output/'error.json').exists():
            print((output/'error.json').read_text('utf8'))
        raise RuntimeError('Controller failed')
    meta = json.loads((output/'manifest.json').read_bytes())
    require(meta['complete'] and meta['seal'] == SEAL and digest(ledger) == meta['sha256']
            and len(ledger.read_bytes().splitlines()) == 24, 'Incomplete trial')
    require(not any(p.is_dir() for p in output.iterdir()), 'Profile cleanup incomplete')
    crosscheck(output)


def main(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and args, 'Use -I -B')
    mode, *args = args
    if mode == '--prepare' and not args:
        require(Path(sys.executable).resolve() == DEV and not SUMMARY.exists(), 'Invalid calibration')
        return prepare()
    if mode == '--audit' and len(args) == 1:
        return crosscheck(Path(args[0]))
    if mode == '--trial' and len(args) == 2:
        require(Path(sys.executable).resolve() == PYTHON, 'Use installed interpreter')
        return supervise(Path(args[0]), args[1].lower())
    require(mode == '--subject' and len(args) == 4 and Path(sys.executable).resolve() == HOST,
            'Unexpected caller')
    output = Path(args[0]).resolve(strict=True)
    require(output.parent == LOCAL and re.fullmatch('estuary-trial-[a-z0-9_]+', output.name),
            'Unexpected output path')
    try:
        require(args[3] == digest(SUMMARY), 'Different calibration')
        verify_selection()
        identity = package(Path(args[1]), args[2], full=False)
        load = controller.load

        def loaded():
            h, suite, observer = load()
            h.stimuli = recover
            return h, suite, observer

        controller.load = loaded
        controller.run(output, identity, SEAL, False)
    except Exception as exc:
        trace = [(Path(frame.filename).name, frame.lineno)
                 for frame in traceback.extract_tb(exc.__traceback__)]
        write(output/'error.json', [type(exc).__name__, trace])
        raise SystemExit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
