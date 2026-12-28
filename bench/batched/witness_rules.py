"""Causal title-witness state and retrospective scoring. No executor or native imports."""
import ast
from dataclasses import dataclass
from hashlib import sha256
from math import inf
from pathlib import Path
from types import SimpleNamespace

from witness_ceiling import BUDGETS, HERE, data, reconstruct, windows


SRC = HERE.parents[1] / 'src'
MODES = ('coissue', 'one', 'seven')
ORDER = (*MODES, *reversed(MODES))


def functions(module, names):
    """Load just the pure speech and title predicates, never their UI dependencies."""
    path = SRC / (module + '.py')
    tree = ast.parse(path.read_bytes(), str(path))
    tree.body = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in names]
    assert sorted(f.name for f in tree.body) == sorted(names)
    scope = {}
    exec(compile(tree, str(path), 'exec'), scope)
    return SimpleNamespace(**{name: scope[name] for name in names})


speech = functions('desk_session', ('lexical', 'caution', 'embedded_text', 'freeze',
                                    'presentation', 'quotation', 'extension'))
titles = functions('desk_ground', ('comparable', 'competing_title'))


def eligible(words):
    return (5 <= len(words) <= 600 and '?' not in words and not speech.quotation(words)
            and not speech.presentation(words) and not speech.freeze(words))


def catalog(order):
    for folder in ('transfer_holdout', 'native_holdout'):
        path = HERE.parent / folder / 'briefs.py'
        tree = ast.parse(path.read_bytes())
        pages, = (n.value for n in tree.body if isinstance(n, ast.Assign)
                  and n.targets[0].id == 'PAGES')
        names = {ast.literal_eval(k): ast.literal_eval(v.elts[0])
                 for k, v in zip(pages.keys, pages.values, strict=True)}
        if sorted(names) == sorted(order):
            return tuple(names[key] for key in order)
    raise ValueError('Unrecognized historical tab order')


def cases():
    """Historical clocks, unannotated page captions and retrospective scoring keys."""
    for row, summary, both, serial in data():
        live, deadlines, timed, first, _ = reconstruct(row, summary, both, serial)
        name, order = row['case']['key'], row['before']['order']
        expected = row['case']['transitions'][0]
        seal, (final, _) = [(t, args) for t, kind, args in row['events'] if kind == 'speech'][-1]
        assert row['peak_age_ms'] < 850 and row['full_audio']
        correction = row['first_end'] + row['case']['gap'] if name in windows.REVOKED else None
        yield SimpleNamespace(key=name, order=order, names=catalog(order),
                              active=order.index(row['before']['key']), live=live, ends=deadlines,
                              final=final, seal=seal, end=row['speech_end'], anchor=first,
                              expected=order.index(expected) if expected in order else None,
                              correction=correction, both=both, serial=serial, timed=timed)


def fingerprint(case):
    return sha256(repr((case.names, case.active, case.live, case.ends, case.final,
                        case.seal)).encode()).hexdigest()


@dataclass(frozen=True)
class Witness:
    index: int
    words: str
    target: int
    scope: tuple


def speaker(event):
    if 'joint_ready' in event:
        return event['joint_label'], event['joint_ready']
    return event.get('attribution'), event.get('attributed', inf)


class History:
    """A previous result affects scheduling only. Process every publication, even skipped ones."""
    def __init__(self, mode):
        assert mode in MODES
        self.limit = 7 if mode == 'seven' else 1
        self.prior = self.last = None

    def publication(self, i, words, target, scope):
        w = self.prior
        if w and (i != self.last[0]+1 or i-w.index > self.limit or w.scope != scope
                  or not scope or w.target != target or not eligible(words)
                  or not words.startswith(self.last[1]) or words == self.last[1]):
            self.prior = None
        self.last = i, words
        if self.prior and windows.extends(w.words, words) and speech.extension(w.words, words):
            return w.index

    def result(self, words, target, scope, event):
        if event is None:
            return
        label, ready = speaker(event)
        if (event['sealed'] or label == 'B' or event.get('op') not in (None, 'tab')
                or any(ops != ['tab'] for _, ops in event['progress'])):
            self.prior = None
        elif (target is not None and scope and eligible(words) and label == 'A'
              and event.get('plan') == ['tab'] and event['fresh']
              and max(event['complete'], ready) < event['deadline']):
            self.prior = Witness(event['index'], words, target, scope)


def exposure(prior, target, event, travel):
    """First exact-current pair and the earliest invalidation. The plan tail may expire."""
    if prior is None or target is None or not event or event.get('op') != 'tab':
        return
    label, at = speaker(event)
    if label != 'A':
        return
    ready = max(at, event['tool'], event['progress'][0][0])
    expiry = event['deadline']
    for stamp, ops in event['progress']:
        if (any(op in ('stop', 'wait') for op in ops) or
                any(a in travel and (b in travel or b == 'repeat') for a, b in zip(ops, ops[1:]))):
            expiry = min(expiry, stamp)
    if ready < expiry:
        return dict(previous=prior, index=event['index'], target=target, at=ready,
                    until=expiry, remaining=expiry-ready, revoked=expiry < event['deadline'])


def judge(case, opportunity):
    if case.correction is not None:
        return 'withdrawn' if opportunity['target'] != case.expected else 'replacement'
    if opportunity['target'] != case.expected:
        return 'wrong'
    if opportunity['revoked']:
        return 'invalidated'
    if case.live[opportunity['previous']][0] + 1e-6 < case.anchor:
        return 'premature'
    return 'correct'


def optimistic(case):
    """Separate idle lanes at every index, free titles, same-index measured costs."""
    result = []
    for i, (start, words) in enumerate(case.live):
        r = case.both[i]
        if r['op'] != 'tab' or r['joint_label'] != 'A' or not eligible(words):
            continue
        ready = start + max(r['joint_ready'], r['tool']) - r['started']
        if ready >= case.ends[i]:
            continue
        for j in range(max(0, i-7), i):
            old = case.live[j][1]
            if not windows.extends(old, words) or not eligible(old):
                continue
            if any(not eligible(case.live[k][1]) or not case.live[k][1].startswith(case.live[k-1][1])
                   for k in range(j+1, i+1)):
                continue
            earlier = [a[j] for a in (case.serial, case.both)]
            if not any(x['plan'] == ['tab'] and x.get('attribution') == 'A' and
                       x['complete']-x['started'] < case.ends[j]-case.live[j][0] for x in earlier):
                continue
            prior = case.timed.get(j, {})
            seen = prior.get('plan') == ['tab'] and prior.get('attribution') == 'A' and (
                prior['complete'] < case.ends[j])
            result.append(dict(previous=j, index=i, observed_prior=seen,
                               both_anchored=case.live[j][0]+1e-6 >= case.anchor,
                               spare=round(case.ends[i]-ready, 2),
                               budget_fit=[case.ends[i]-ready > b for b in BUDGETS]))
    return result
