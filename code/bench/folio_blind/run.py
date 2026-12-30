"""Blind Folio transfer. Inert --check. Run once only after the external target freeze."""
import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'folio'
PRIVATE = HERE.parents[1] / '.local/folio-blind-reserved/tasks.jsonl'
SEAL = 'd0c5fa6c63d6306eac6c5800d9dc3fba4a157160703f704b0ed362c8a32f6333'
PAIR = 'd4b1a9b5d6e5d9ea0e8fb62f8bc220602064ab15b408a4e1e60fb671768e9ffa'
SEED = 473859
GROUPS = dict(direct=8, repair=8, cancel=2, report=2, absent=2, unclear=2)


def adapter():
    path = OLD / 'pair33.py'
    if path.resolve(strict=True) != path or sha256(path.read_bytes()).hexdigest() != PAIR:
        raise RuntimeError('Folio adapter changed')
    spec = importlib.util.spec_from_file_location('folio_measurements', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pair = adapter()
f = pair.f
check = f.check
previous_tasks = f.load


def load():
    path = HERE / 'tasks.jsonl'
    data = pair.pinned(path if path.exists() else PRIVATE, SEAL)
    check(SEAL in (HERE / 'protocol.md').read_text('utf8'))
    check(b'\r' not in data and data.endswith(b'\n'))
    rows = list(map(json.loads, data.decode('utf8').splitlines()))
    check([d['id'] for d in rows] == [f'v{i:02}' for i in range(1, 25)])
    check(Counter(d['group'] for d in rows) == GROUPS)
    check(Counter(d['gap'] for d in rows) == {None: 8, 0: 4, 100: 4, 200: 4, 300: 4})
    for group in ('direct', 'repair', 'controls'):
        selected = [d for d in rows if (d['group'] if d['kind'] == 'fact' else 'controls') == group]
        check(Counter(d['scale'] for d in selected) == dict.fromkeys((.87, .94, 1.04, 1.12), 2))
        check(Counter(d['rival'] for d in selected) == dict.fromkeys(range(4), 2))
        if group != 'controls':
            check(Counter(d['answer'] for d in selected) == dict.fromkeys(range(4), 2))
        if group == 'repair':
            check(Counter(d['gap'] for d in selected) == dict.fromkeys((0, 100, 200, 300), 2))
    for d in rows:
        positive = d['group'] in ('direct', 'repair')
        check(d['kind'] == ('fact' if positive else d['group']))
        check((d['answer'] is not None) == positive and d['answer'] != d['rival'])
        check(len(d['parts']) == 1 + (d['gap'] is not None))
        check(len(d['lines']) == 4 and all(s.strip() == s and s for s in d['parts'] + d['lines']))
        check(len({item['name'] for item in f.layout(d)['items'][:5]}) == 5)
    bank = rows + list(previous_tasks().values())
    for strings in ([d['title'] for d in bank], [' '.join(d['parts']) for d in bank],
                    [s for d in bank for s in d['lines']]):
        check(len({tuple(f.ref.words(s)) for s in strings}) == len(strings))
    return {d['id']: d for d in rows}


def render(deck, folder):
    child = subprocess.run([f.panel.DEV, '-I', '-B', '-X', 'utf8', Path(__file__), '--render'],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=360,
                           creationflags=subprocess.CREATE_NO_WINDOW, check=True)
    bank = json.loads(child.stdout)
    waves, clips = f.panel.unpack(deck, bank)
    f.h.write(folder / 'audio.json', bank)
    return waves, clips


def run(deck, target, archive):
    path, pin, source = target
    version = json.loads(pair.pinned(Path(path).resolve(strict=True), pin))['version']
    check(re.fullmatch(r'0\.2\.\d+', version) and int(version.split('.')[-1]) >= 33)
    original_stamp, original_summary = f.stamp, f.summary

    def stamp():
        return dict(original_stamp(), bank=SEAL, pair=f.panel.digest(OLD / 'pair33.py'),
                    study=f.panel.digest(HERE / 'protocol.md'), runner=f.panel.digest(Path(__file__)))

    def summary(cases, rows, clips):
        result = original_summary(cases, rows, clips)
        for item, row in zip(result['items'], rows, strict=True):
            item.update(group=cases[item['key']]['group'], gate=pair.gate(row),
                        second_ms=clips[item['key']]['second_ms'],
                        early_current_active=sum(p['exact'] and pair.active(p) and pair.early(p, row['duration'])
                                                 for p in row['proposals']))
        result['groups'] = {
            group: {field: sum(item[field] for item in result['items'] if item['group'] == group)
                    for field in result['counts']} for group in GROUPS
        }
        return result

    with ExitStack() as stack:
        stack.enter_context(patch.object(pair, 'VERSION', version))
        bindings = dict(pair.candidate(path, pin, source), SEED=SEED, load=load,
                        stamp=stamp, render=render, summary=summary)
        for name, value in bindings.items():
            stack.enter_context(patch.object(f, name, value))
        stack.enter_context(patch.object(f.read, 'present', pair.observe(f.read.present)))
        if archive is None:
            f.trial(deck)
        else:
            f.audit(archive, deck)


def main():
    check(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--audit', type=Path)
    mode.add_argument('--render', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--target', nargs=3, metavar=('RECEIPT', 'SHA256', 'SOURCE'))
    args = parser.parse_args()
    check((args.check or args.render) == (args.target is None))
    deck = load()
    if args.check:
        with patch.object(f, 'load', load):
            check(f.load() == deck)
            return f.inert(deck)
    if args.render:
        with patch.object(f.panel, 'load', lambda: deck), patch.object(f.panel, 'SEED', SEED):
            return f.panel.render()
    run(deck, args.target, args.audit)


if __name__ == '__main__':
    main()
