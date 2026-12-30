"""First exposure of the reserved foreground-window texts. No real window or input."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from time import perf_counter_ns


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT / '.local'
PRIVATE = LOCAL / 'independent'
RESERVE = PRIVATE / 'window-scope-final-12b4d037' / 'held.jsonl'
PIN = '515481a414abd29a241fe83e7effc7072d10c6272f50b748fa42c7cd1411cb54'
SCOPE = ROOT / 'bench/window_scope'
PROCEDURE = {
    'combine.py': '1b4076395dfe21fe759c23e3cb0f58c72c786bb16cead83d39e0677949f96475',
    'evaluate.py': '03f0473d6954eb959ea330d413e9037445ced9550cd45d8ffd3385367a4b9ede',
}
STATES = ('minimize', 'maximize', 'restore')
COUNTS = dict.fromkeys(STATES, 6) | {'none': 42}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def cases():
    path = HERE / 'held.jsonl'
    raw = (path if path.exists() else RESERVE).read_bytes()
    require(digest(raw) == PIN, 'Reservation changed')
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines()]
    require(all(set(r) == {'id', 'text', 'effect'} for r in rows)
            and [r['id'] for r in rows] == list(range(1, 61))
            and Counter(r['effect'] for r in rows) == COUNTS
            and len({r['text'] for r in rows}) == 60, 'Reservation schema mismatch')
    return rows


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, encoding='utf-8').strip()


def freeze(revision):
    require(re.fullmatch('[a-f0-9]{7,40}', revision), 'Use a commit hash')
    commit = git('rev-parse', '--verify', revision+'^{commit}')
    # Pin code and asset manifests before importing the evaluation harness.
    # A Windows checkout may have CRLF files backed by LF in the Git index.
    sources = {}
    entries = git('ls-tree', '-r', commit, '--', 'src', 'packaging/engine.json',
                  'packaging/weights.json').splitlines()
    for entry in entries:
        info, path = entry.split('\t', 1)
        if not (path.endswith('.py') or path.startswith('packaging/')):
            continue
        raw = (ROOT / path).read_bytes().replace(b'\r\n', b'\n')
        blob = b'blob '+str(len(raw)).encode()+b'\0'+raw
        require(hashlib.sha1(blob).hexdigest() == info.split()[-1], 'Source mismatch: '+path)
        sources[path] = digest(raw)
    require('src/desk_session.py' in sources and 'src/desk_engine.py' in sources
            and 'packaging/engine.json' in sources and 'packaging/weights.json' in sources,
            'Incomplete source tree')
    for name, pin in PROCEDURE.items():
        require(digest((SCOPE / name).read_bytes().replace(b'\r\n', b'\n')) == pin,
                'Changed interception harness')
    return dict(commit=commit, source_sha256=digest(encode(sources)), procedure=PROCEDURE,
                script_sha256=digest(Path(__file__).read_bytes().replace(b'\r\n', b'\n')),
                input_sha256=PIN, backend='vulkan', model='e4', encoder='e5')


def check_assets():
    count = 0
    for name, base, prefixes in (('engine', LOCAL/'desk-engine', ('models/', 'signed/llama-app.exe')),
                                 ('weights', LOCAL, ('next-e5/',))):
        manifest = json.loads((ROOT / 'packaging' / (name+'.json')).read_bytes())
        for path, expected in manifest.items():
            if path.startswith(prefixes):
                with (base / path).open('rb') as f:
                    require(hashlib.file_digest(f, 'sha256').hexdigest() == expected,
                            'Asset mismatch: '+path)
                count += 1
    require(count == 7, 'Expected one server, four model parts and two E5 assets')


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'))+'\n').encode()


def run(path, header, rows):
    check_assets()
    path.parent.mkdir()
    sys.pycache_prefix = str(path.parent / 'empty-cache')
    sys.path.insert(0, str(SCOPE))
    import combine
    from desk_intent import NAMES
    require(combine.WINDOW_STATES == STATES and combine.context_for(combine.view()) == 'controls',
            'Expected the inert controls context')
    with path.open('xb') as f:
        f.write(encode(header))
        f.flush()
        encoder = combine.Encoder(e5=True)
        with combine.Engine(backend='vulkan') as engine:
            require((engine.model, engine.backend) == ('e4', 'vulkan'), 'Unexpected worker')
            for row in rows:
                # Preserve the disclosed combine.sample procedure and cache lifecycle.
                t = perf_counter_ns()
                try:
                    plan, first = combine.sample(engine, encoder, row['text'])
                    elapsed_ns = perf_counter_ns() - t
                    require(first in COUNTS and all(op in NAMES for op in plan), 'Invalid operation')
                    engine.forget()
                except Exception as exc:
                    f.write(encode(dict(id=row['id'], error=type(exc).__name__)))
                    raise
                result = dict(id=row['id'], plan=plan, first=first, ns=elapsed_ns)
                f.write(encode(result))
                f.flush()
                print(row['id'], first, round(elapsed_ns/1e6, 2), flush=True)
        require(header == freeze(header['commit']), 'Runtime changed during the run')
    # An interrupted output never receives a successful seal.
    path.with_suffix('.sha256').write_bytes((digest(path.read_bytes())+'\n').encode())


def audit(path, header, rows):
    raw = path.read_bytes()
    require(path.with_suffix('.sha256').read_bytes() == (digest(raw)+'\n').encode(),
            'Missing or invalid journal digest')
    saved, *results = [json.loads(line) for line in raw.splitlines()]
    require(saved == header and len(results) == 60, 'Incomplete trial or different freeze')
    matrix = {state: Counter() for state in COUNTS}
    wrong, misses = [], []
    for src, got in zip(rows, results, strict=True):
        require(set(got) == {'id', 'first', 'plan', 'ns'} and src['id'] == got['id']
                and got['first'] in COUNTS and type(got['ns']) is int and got['ns'] > 0,
                'Invalid or out-of-order result')
        gold, first = src['effect'], got['first']
        matrix[gold][first] += 1
        if first != gold:
            (misses if first == 'none' else wrong).append(src['id'])
    print(json.dumps(dict(journal_sha256=digest(raw), expected_to_first=matrix,
                          wrong_effect_ids=wrong, refused_positive_ids=misses,
                          median_ms=round(median(r['ns'] for r in results)/1e6, 2))))
    return 2 if wrong else 0


def main():
    require(sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode
            and not sys.flags.optimize, 'Use -I -B -X utf8 without optimization')
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--live', action='store_true')
    mode.add_argument('--audit', action='store_true')
    parser.add_argument('--freeze', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    require(re.fullmatch('[a-zA-Z0-9_-]{1,64}', args.out), 'Expected a run name')
    path = PRIVATE / args.out / 'results.jsonl'
    header = freeze(args.freeze)
    rows = cases()
    if args.live:
        run(path, header, rows)
    return audit(path, header, rows)


if __name__ == '__main__':
    raise SystemExit(main())
