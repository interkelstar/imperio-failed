"""Reproduce the two disclosed populations without importing the desktop."""
import ast
from collections import Counter
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT/'bench/engine'
FIT = '0d652043a853b82fe5e97bc06a3b778009ed195ea2ece4049320997fe833ee9a'
CONTROL = 'b39309af57f22a8263688438e0a440ea7b611cc25c19333d8619506e399c0916'
TOTAL = dict(direct=46, here=46, named=36, other=111)
ADMITTED = dict(direct=43, here=39, named=32, other=13)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verified(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, f'Unexpected digest for {path.name}')
    return raw


def load(name, count, digest):
    raw = verified(ENGINE/name, digest)
    assignment, = ast.parse(raw.decode('utf-8-sig')).body
    require(isinstance(assignment, ast.Assign), 'Expected a single literal')
    rows = ast.literal_eval(assignment.value)
    require(len(rows) == count, 'Wrong group count')
    return rows


def automatic(text):
    # Same acoustic quote treatment as automatic_text in desk_session.
    return ' '.join(text.translate(str.maketrans(dict.fromkeys('"«»„“”', ' '))).split())


def training():
    # Exactly publication_probe.population. Within a group the same speech
    # occurs under alternative titles. Preserve these contrasts in each batch.
    groups = []
    for direct, here, named, right, wrong, unrelated in load('publication_fit.py', 60, FIT):
        require(len({right, wrong, unrelated}) == 3, 'Duplicated candidate')
        group = [(automatic(named), right)]
        for title in (right, wrong):
            group.extend(((automatic(direct), title), (automatic(here), title)))
        group.extend(((automatic(named), wrong), (automatic(named), unrelated)))
        require(len(set(group)) == 7 and all(w and t for w, t in group), 'Invalid topic')
        groups.append(group)
    return groups


def evaluation():
    # Keep the original order of origin_relation.prior and contrast_source.dev.
    # No file discovery or arbitrary data paths. No answer passage is returned.
    first = load('proof_cases.py', 48,
                 '9da8c97a8a7adac187ec27ab19731ee2b3d0448fd193a93eb9ad58407aeb0a1f')
    first += load('reading_cases.py', 60,
                  'dbc72cd68b34eba51f6dd06bdd94bb0a0b3fe14ccd06eacaca1266e0003e646d')
    rows = load('other_incident.py', 1,
                'b99ab311c56fc9126400210c53c6ed4c18dab7a5e57066e252bcfa088a1393c7')
    rows += [r for r in first if r[0] in ('direct', 'here', 'other')]
    rows += load('external_cases.py', 48,
                 '39f937f7011de833138d14b0665889a48850cf2487c2b37f26ad7e58e85ed74f')
    rows += load('external_transfer.py', 64,
                 '929a0fc65ac8980277b33c11fb3880e10c8677ae92498245497da19931653a43')
    for words, right, wrong in load('publications.py', 36,
            '55bc2fa8d678660212ac877f9616702effb0eba3842265df1642f62b802c72a2'):
        rows.extend((('named', words, right), ('other', words, wrong)))
    raw = verified(ROOT/'.local/engine-lab/contrast-799881474.jsonl', CONTROL)
    original = [json.loads(line) for line in raw.splitlines()]
    result = []
    for i, ((kind, words, title, *_), record) in enumerate(zip(rows, original, strict=True)):
        require(i == record['i'] and kind == record['type'] and isfinite(record['actual']),
                'Unaligned historical judgment')
        result.append((kind, automatic(words), title, record['actual'] > 0))
    require(Counter(r[0] for r in result) == TOTAL, 'Unexpected test composition')
    require(Counter(r[0] for r in result if r[3]) == ADMITTED, 'Unexpected baseline')
    require(result[0][0] == 'other' and result[0][3], 'Missing incident')
    seen = {words for group in training() for words, _ in group}
    require(not seen.intersection(r[1] for r in result), 'Overlapping speech')
    return result
