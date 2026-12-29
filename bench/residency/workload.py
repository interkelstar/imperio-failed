"""Construct a fixed text workload without importing a desktop, UIA or input stack."""
import ast
from collections import namedtuple
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
REPLAY = ROOT/'.local/drift-replay-rbv7yg0t/receipts.jsonl'
DECK = 'bench/drift_holdout/deck.json'
OLD = 'bench/drift_holdout/evidence/trial/receipts.jsonl'
PINS = {
    DECK: '9af75ca849b4a28c48d6abf83a957f5d565d653d73503b2911a2145d15ea7bf4',
    OLD: '6bf0b2e8cc528bf404fba238862327d41221a95854ab4fdb3276ca07d4daa8f3',
    'src/desk_engine.py': '133fb915d64a6d6fc5960c16911aa1506c1060089288c3befef23ca847d4d947',
    'src/desk_intent.py': 'fb056e8d9176bbc67037e1d90a043f36f767a20c3b5b8d24a551f7da2c9af3d0',
    'src/desk_ground.py': 'ea7efa5d96f468265ef2f32060680c2d62636a69701c085f3488ae3335e2b8dd',
    'src/desk_actions.py': '0d62f7788cdfca8c7b1f3aaaa8bc4630377f3ea542bb65448169b6c4eabcb030',
    'bench/engine/transport.py': 'bf088e5b12706426c0f83579acc3fb7d2cc756119f93a519175385a39028f265',
    'bench/engine/compare.py': 'b6d1db4bad3ba4add16507dae4b25d7d33a000fa691ecf74fa26f991d7d78b1c',
    'bench/engine/memory.py': '76b4804b62a079f948ac20c4b789cab814c3df03ca5ffb611bfdf129ce276440',
    'bench/engine/memory_edge.py': 'b05a369b6738f11e909a2d4b3125742f739c3a4ba38d4b389e64bc9fc02d05d2',
}
REPLAY_SHA = 'e55ca4a645db378e1ca4c0d8fb1a8b37997219d0575c0c5020a190de6476658d'
POLICIES = ('scope', 'reported', 'proposal', 'purpose')
KEYS = ('b2710', 'b2703', 'b2714', 'b2715', 'b2724', 'b2717')
PRIMARY = KEYS[0], KEYS[2]
Order = namedtuple('Order', 'op arg', defaults=[''])


def pinned(name):
    path = ROOT/name
    assert path.resolve(strict=True) == path
    data = path.read_bytes().replace(b'\r\n', b'\n')
    assert sha256(data).hexdigest() == PINS[name], name
    return data


def fingerprints():
    for name in PINS:
        pinned(name)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def history():
    assert REPLAY.resolve(strict=True) == REPLAY
    data = REPLAY.read_bytes()
    assert sha256(data).hexdigest() == REPLAY_SHA
    rows = []
    for record in map(json.loads, data.splitlines()):
        key = record['key']
        assert record['result']['final_matches_baseline']
        events = record['timing']['events']
        final = max(e['start_ms'] for e in events if e['op'] == 'speech' and e['sealed'])
        calls = [e for e in events if e['op'] == 'receive' and e['start_ms'] >= final]
        assert calls[0]['slot'] == 0
        signature = [(e['slot'], e['limit']) for e in calls[1:5]]
        if key in PRIMARY:
            assert signature == [(2, 84), (2, 6), (2, 4), (2, 6)]
            durations = [round(e['duration_ms'], 2) for e in calls[1:5]]
            rows.append(dict(key=key, receive_ms=durations, total_ms=round(sum(durations), 2)))
        else:
            assert key == 'b2724' and signature[0] == (1, 6)
            rows.append(dict(key=key, receive_ms=[]))
    assert [r['key'] for r in rows] == [*PRIMARY, 'b2724', *PRIMARY]
    return rows


def pure(api):
    """Only import the pinned, pure label and question formatters."""
    namespace = dict(dataclass=dataclass, json=json, choices=api.choices, Changed=ValueError,
                     Refused=ValueError)
    for file, names in (
            ('src/desk_actions.py', {'comparable', 'strip_signature'}),
            ('src/desk_ground.py', {'catalog', 'base_catalog', 'tab_rows', 'number', 'options', 'OnPage',
                                    'TAB_KIND', 'SOURCE_KIND', 'confirm_reference', 'reversed_strip'})):
        tree = ast.parse(pinned(file), file)
        definitions = {}
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)):
                definitions[node.name] = node
            elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                definitions[node.targets[0].id] = node
        tree.body = [node for name, node in definitions.items() if name in names]
        assert len(tree.body) == len(names)
        exec(compile(tree, file, 'exec'), namespace)
    return SimpleNamespace(**namespace)


def current():
    return True


class Capture:
    """Freeze requests independently of live model responses. No execution path."""
    def __init__(self):
        self.calls = []

    def ask(self, prompt, limit, *, current, on_token=None, **kw):
        assert current() and set(kw) <= {'grammar', 'prefix', 'attribution', 'withdrawal', 'slot'}
        self.calls.append((self.name, prompt, limit, kw))
        if self.name == 'proposal':
            self.name = 'purpose'
            return 'YES'
        return self.reply

    def add(self, name, fun, *args, reply='A', **kw):
        self.name, self.reply = name, reply
        return fun(self, *args, **kw)


def public(api):
    """Only literals before the first JSON speech field may enter the public set."""
    def extract(marker):
        c = Capture()
        c.add('reported', api.reported, marker, current)
        c.add('proposal', api.corroborate, marker, (Order('tab'),), current, reply='CONTROL')
        result = {'scope': api.SCOPE_PRIME}
        for name, prompt, _, _ in c.calls:
            boundary = json.dumps(marker)
            assert prompt.count(boundary) == 1
            result[name] = prompt.split(boundary)[0]
        return result
    fixed = extract('RESIDENCY_SYNTHETIC_01')
    assert extract('UNRELATED_402') == fixed and tuple(fixed) == POLICIES
    assert all(v and '<|' not in v and '|>' not in v for v in fixed.values())
    return fixed


def layouts(api, ordinary):
    fixed = public(api)
    assert list(ordinary) == list(range(3, 15))
    kept = [v for v in ordinary.values()
            if v not in (api.ANSWER_PROMPT, api.CURRENT_FACT, api.AFTER_QUESTION, api.RESEARCH_SCOPE)]
    assert len(kept) == 8
    result = {}
    for arm, prefixes in dict(A=ordinary.values(), B=[*ordinary.values(), fixed['scope']],
                              C=[*ordinary.values(), *fixed.values()], D=[*kept, *fixed.values()]).items():
        checks = dict(enumerate(prefixes, 3))
        assert checks[3] == api.AFTER_VISIT and checks[4] == api.SCROLL_SOURCE
        assert all(not x.startswith(y) for i, x in checks.items() for j, y in checks.items() if i != j)
        result[arm] = checks
    return result


def schedules(api):
    fmt = pure(api)
    deck = json.loads(pinned(DECK))
    cases = {v[0]: v for v in deck['requests']}
    records = {r['key']: r for r in map(json.loads, pinned(OLD).splitlines())}
    for key in KEYS:
        row = records[key]
        _, site, _, original, route, fact, *_ = cases[key]
        pages = deck['sites'][site]['pages']
        before = row['before']
        tabs = [SimpleNamespace(uid=i+1, name=pages[k][0], selected=k == before['key'], complete_name=True)
                for i, k in enumerate(before['order'])]
        scene = SimpleNamespace(tabs=tabs, selected=next(t for t in tabs if t.selected),
                                incomplete=False, private=False, window='synthetic')
        labels = [v for v, _ in fmt.tab_rows(tabs, SimpleNamespace(tabs=()))]
        speech = next(data[0] for _, e, data in reversed(row['events']) if e == 'speech' and data[1])
        orders = next(data for _, e, data in reversed(row['events']) if e == 'plan')
        disputed = orders[0] == 'open'
        commands = tuple(map(Order, orders))
        projected = (Order('tab'), *commands[1:]) if disputed else commands
        c = Capture()
        c.add('plan', api.plan, speech, context=api.BROWSER, current=current, location='none',
              reply='["Wait"]')
        if disputed:
            c.add('scope', api.resolve_scope, speech, (), 'none', commands, current, reply='["Wait"]')
            c.add('reported', api.reported, speech, current)
            c.add('proposal', api.corroborate, speech, projected, current, reply='CONTROL')
            assert tuple(v[0] for v in c.calls[1:]) == POLICIES
        if key == 'b2715':
            c.add('reported', api.reported, speech, current)
            boundary = len(c.calls)
        else:
            local = route[0] == 'fact'
            destination = before['key'] if local else route[0]
            title, _, paragraphs = pages[destination]
            if local:
                # Exercise the fallback from visible_question to CURRENT_FACT.
                c.add('question', api.passive_request, speech, current, reply='B')
                c.add('evidence', api.requests_evidence, speech, current)
                c.add('research', api.research_scope, speech, current)
                c.add('byline', api.source_permits, speech, title, current)
            else:
                step = 'SelectTab'
                if len(projected) > 1:
                    step += ' (#1 in '+', '.join(api.NAMES[o.op] for o in projected)+')'
                question = json.dumps(speech, ensure_ascii=False)+'\nStep: '+step
                kind = fmt.SOURCE_KIND if len(projected) > 1 and projected[1].op in ('read', 'find') else fmt.TAB_KIND
                pos = before['order'].index(destination)
                c.add('catalog', fmt.options, kind, labels, current, question, reply=str(pos+1))
                # The original synthetic request is a controlled second reading,
                # not an assertion about an unlogged alternate decoder output.
                readings = [speech, original] if key in PRIMARY else [speech]
                for text in readings:
                    c.add('confirm', fmt.confirm_reference, text, scene, tabs[pos], current, reply=str(pos+1))
                for text in readings:
                    c.add('attribution', api.attribution_conflict, text, current)
                    c.add('withdrawal', api.withdrawal_conflict, text, current)
                if key == 'b2717':
                    c.add('visit_question', api.visit_question, speech, current, reply='information')
                    c.add('visit_goal', api.visit_goal, speech, current, reply=next(iter(api.DEMANDS)))
            boundary = len(c.calls)
            if route[-1] == 'end':
                c.add('position', api.visit_position, speech, current, reply=next(iter(api.POSITION_STATES)))
            else:
                assert route[-1] == 'fact'
                labels_text = [p[2] for p in paragraphs]
                index = [p[0] for p in paragraphs].index(fact)
                selected, proof = c.add('passage', fmt.OnPage(speech, title).choose, labels_text,
                                        current, reply=str(index+1))
                assert index == selected
                c.name = 'line'
                c.ask(proof+json.dumps(labels_text[index], ensure_ascii=False), 5, current=current,
                      slot=1, grammar='root ::= "yes" | "no"')
                if local:
                    c.add('line_proof', api.line_permits, speech, title, labels_text[index], current)
                    c.add('inquiry', api.inquiry_conflict, speech, current)
                    boundary = len(c.calls)
                if key == 'b2710':
                    c.add('single', api.single_evidence, speech, title, labels_text[index], current)
        yield dict(key=key, prepare=fmt.catalog(fmt.TAB_KIND, labels), boundary=boundary, calls=c.calls)
