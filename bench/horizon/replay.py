r"""Replay two bounded workers on previously published synthetic ASR clocks.

No app imports, model, UI access, microphone or network. Run from the repository
with .local\py\python.exe -I -B -S -X utf8 bench\horizon\replay.py [--local].
"""
import argparse
import ast
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[2]


def read(path, digest):
    data = (ROOT / path).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected study input {path}')
    return data.decode('utf-8-sig')


@dataclass(frozen=True)
class Frame:
    start: float
    until: float
    scope: tuple
    closed: str


@dataclass(frozen=True)
class Trial:
    # Only frames go to the simulated scheduler. Everything else is scoring data.
    key: str
    group: str
    first_words: int
    second_onset: float
    end: float
    ui: float
    frames: tuple


def length(text):
    return len(''.join(c if c.isalnum() else ' ' for c in text).split())


def witness():
    # Same published labels and clocks as bench/batched/retention.py.
    labels = read('bench/batched/witness_phrases.py',
                  '591963121d5ab622df2c54886b684bc225156c70ef4a6e1af881c09a4de2899a')
    rows = ast.literal_eval(ast.parse(labels).body[0].value)
    records = [json.loads(line) for line in read(
        'bench/batched/evidence/dry-witness.jsonl',
        '1b6132c0e9ff95d542cc1405a43f53cc3ce568f3c9d8a16304c0d040020aefb8').splitlines()]
    clocks = {r['index']: r['boundary'] - r['start'] for r in records if r['group'] == 'calibration'}
    assert len(rows) == len(clocks) == 16 and min(clocks.values()) > 0
    for mode in ('one', 'seven'):
        cases = []
        for c in records:
            if c['group'] != 'trial' or c['mode'] != mode:
                continue
            frames = tuple(Frame(r['onset'], r['revised'], (r['epoch'], r['turn']),
                                 r['words'][:r['formed'] or 0])
                           for r in c['records'] if not r['sealed'])
            i = c['index']
            cases.append(Trial(str(i), rows[i][0], length(rows[i][1]), c['correction'],
                               min(c['end'], c['release']), clocks[i], frames))
        assert sorted(int(c.key) for c in cases) == list(range(16))
        yield mode, cases


def local(ui):
    # Already disclosed synthetic logs in docs/desktop-latency.md.
    # Hand annotations describe a first request in uncut audio for scoring only.
    specs = (
        ('flow', '.local/flow_holdout/trial-1798454210116458500.jsonl',
         '4d2d5919ba262eae63119746b3a81f116c3f668fb29c6a5d490d557087940461',
         {'b51': 5, 'b52': 5, 'b53': 6, 'b54': 6, 'b55': 5, 'b56': 6},
         {'b51', 'b52', 'b53', 'b54', 'b55', 'b58'}, {'b57', 'b59', 'b60'}),
        ('short', '.local/independent/continuous-1798487317869151600.jsonl',
         'a088a1cc017e56b85be90ed00469e949217577d0a74f52324393ae18190af23e',
         {'c09': 5}, {'c01', 'c02', 'c04', 'c09'}, {'c07'}),
    )
    for mode, path, digest, spans, dependent, adversarial in specs:
        cases = []
        for line in read(path, digest).splitlines():
            c = json.loads(line)
            label = c['case']
            key = label['key']
            phrases = label['phrase']
            onset = c['first_end'] + label['gap'] if len(phrases) > 1 else 0
            group = 'continue' if key in dependent else 'unsafe' if key in adversarial else 'other'
            count = spans.get(key, length(phrases[0]))
            # No epoch, formed length or release marker. Use the text left
            # of the last space and stop at first seal or reference audio end.
            end = c['speech_end']
            pending = []
            for t, name, data in c['events']:
                if name != 'speech':
                    continue
                text, sealed = data
                if sealed or t >= end:
                    end = min(end, t)
                    break
                pending.append((t, text[:max(0, text.rfind(' '))]))
            times = [t for t, _ in pending] + [end]
            frames = tuple(Frame(t, times[i+1], (0, 0), s) for i, (t, s) in enumerate(pending))
            cases.append(Trial(key, group, count, onset, end, ui, frames))
        yield mode, cases


def proposals(frames, service):
    """One running job. Replace queued work on each new closed span."""
    changed = [i for i, r in enumerate(frames) if r.closed and r.scope[0] >= 0
               and (not i or (r.scope, r.closed) != (frames[i-1].scope, frames[i-1].closed))]
    done = i = 0
    while i < len(changed):
        start = max(done, frames[changed[i]].start)
        while i+1 < len(changed) and frames[changed[i+1]].start <= start:
            i += 1
        done = start + service
        yield done, changed[i]
        i += 1


def retained(frames, i, j):
    """A proposal cannot reappear after its source span changed."""
    base = frames[i]
    stop = len(base.closed)
    return all(r.scope == base.scope and r.closed.startswith(base.closed)
               and (len(r.closed) == stop or not r.closed[stop].isalnum())
               for r in frames[i:j+1])


def replay(frames, service, guard):
    """One separate exact-check worker. Busy time includes failed attempts."""
    drafts = list(proposals(frames, service))
    busy = 0
    for j, r in enumerate(frames):
        start = max(r.start, busy)
        if start >= r.until:
            continue
        # A first draft can wake the worker during a live revision. The
        # current speech is checked once, never once per pending proposal.
        live = [(done, i) for done, i in drafts if done < r.until and retained(frames, i, j)]
        if not live:
            continue
        start = max(start, live[0][0])
        latest = max(i for done, i in live if done <= start)
        busy = start + guard
        yield frames[latest], r, busy


def score(case, service, guard, extra):
    """Optimistic timing only. No vote or target is granted by a word count."""
    for hint, row, ready in replay(case.frames, service, guard):
        if row.start < case.second_onset or row.start >= case.end:
            continue
        if length(hint.closed) < case.first_words or length(row.closed) < case.first_words + extra:
            continue
        dispatch = ready + case.ui
        if dispatch < min(case.end, row.until):
            return round(row.until-dispatch, 1), round(case.end-dispatch, 1)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local', action='store_true', help='Add two published local logs')
    parser.add_argument('--detail', action='store_true', help='Show first live margins by key')
    args = parser.parse_args()
    datasets = list(witness())
    ui = median(c.ui for c in datasets[0][1])
    if args.local:
        datasets.extend(local(ui))
    print('caps_ms proposal / current-check / extra reference words')
    for service, guard, extra in [(436, cost, 3) for cost in (100, 170, 230, 320, 350)] + [
            (600, 100, 3), (900, 100, 3), (436, 100, 2), (436, 100, 4)]:
        print(service, guard, extra)
        for mode, cases in datasets:
            count = Counter(c.group for c in cases)
            hits = Counter()
            detail = {}
            for c in cases:
                margin = score(c, service, guard, extra)
                if margin:
                    hits[c.group] += 1
                    detail[c.key] = margin
            print(' ', mode, ' '.join(f'{k}={hits[k]}/{count[k]}' for k in sorted(count)))
            if args.detail:
                print('    remaining ms [revision, end]', json.dumps(detail, sort_keys=True))


if __name__ == '__main__':
    main()
