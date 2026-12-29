"""Read synthetic relation annotations. No language or target vocabulary."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ROLES = ('o', 's', 'x', 'q', 'm')
SCOPE = ('none', 'here', 'away')


def tokens(raw, *, annotated=False):
    # Markup belongs only to independent training annotations.
    # An untrusted transcript with angle brackets gets no privileged treatment.
    pieces, labels, buf, current, spans = [], [], [], 'o', Counter()

    def end():
        if buf:
            pieces.append(''.join(buf))
            labels.append(ROLES.index(current))
            buf.clear()

    i = 0
    while i < len(raw):
        c = raw[i]
        if c.isalnum():
            buf.append(c.casefold())
        else:
            end()
            if c == '<' and annotated:
                i = raw.index('>', i)
                mark = raw[raw.rindex('<', 0, i)+1:i]
                if current != 'o':
                    assert mark == '/'+current and len(labels) > start
                    current = 'o'
                else:
                    assert mark in ROLES[1:]
                    current, start = mark, len(labels)
                    spans[mark] += 1
        i += 1
    end()
    assert current == 'o' and pieces
    return ' '.join(pieces), labels, spans


def read(path):
    data = path.read_bytes()
    print(path.name, sha256(data.replace(b'\r\n', b'\n')).hexdigest())
    return [json.loads(line) for line in data.splitlines()]


def examples():
    seen = set()
    for person in ('a', 'b'):
        path = HERE / f'train_{person}.jsonl'
        dist = Counter()
        for row in read(path):
            mode = row['mode']
            speech, tags, spans = tokens(row['text'], annotated=True)
            assert mode in SCOPE and speech not in seen
            assert spans['s'] == int(mode == 'away'), row
            assert mode != 'none' or not (spans['q'] or spans['m'])
            assert tokens(speech)[0] == speech and len(tags) == len(speech.split())
            seen.add(speech)
            dist[mode] += 1
            yield speech, SCOPE.index(mode), tags
        print(person, dict(dist))


def questions(extra=False):
    inputs = [HERE.parent / 'referents' / name for name in ('held.jsonl', 'questions.jsonl')]
    if extra:
        inputs.append(HERE / 'fresh.jsonl')
    for path in inputs:
        rows = read(path)
        keys = set()
        for row in rows:
            assert row['id'] not in keys
            keys.add(row['id'])
            target, titles = row['target'], row['tabs']
            assert 2 <= len(titles) <= 24 and (target is None or 0 < target < len(titles))
            assert (target is None) == (row['goal'] in ('stay', 'reject'))
            assert row['goal'] in ('stay','reject','answer','visit','edge','other')
            if row.get('answer') is not None:
                assert 0 <= row['answer'] < len(row['lines'])
            yield path.stem, row


if __name__ == '__main__':
    training = {row[0] for row in examples()}
    cases = list(questions())
    assert training.isdisjoint(tokens(r['speech'])[0] for _,r in cases)
    print(len(training), len(cases))
