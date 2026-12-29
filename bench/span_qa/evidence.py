"""Span selection without an answer key, role classifier or actuator."""
from math import isfinite
from time import perf_counter as clock


def check(condition):
    if not condition:
        raise ValueError('Invalid span experiment')


def inputs(encode, question, title, rows):
    """Keep title and all paragraphs in the same attention context."""
    check(title and question and rows)
    segments = [(0, title), *rows]
    ids = [0, *encode(question), 2, 2]
    start = len(ids)
    locations = []
    for key, text in segments:
        tokens = encode(text)
        check(tokens)
        ids.extend(tokens)
        locations.extend((key, j) for j in range(len(tokens)))
    # Paragraph ownership must agree with encoding the entire document.
    check(ids[start:] == encode(' '.join(t for _, t in segments)))
    ids.append(2)
    check(len(ids) <= 512)
    return ids, start, locations


def select(left, right, start, owners, meaningful):
    """Compare every possible short document span to the joint CLS score."""
    check(len(left) == len(right) == start + len(owners) + 1 and owners)
    check(len(meaningful) == len(owners) and all(map(isfinite, left + right)))
    null = left[0] + right[0]
    best = float('-inf')
    tied = False
    alternatives = set()
    for lo, (line, _) in enumerate(owners):
        for hi in range(lo, min(len(owners), lo+30)):
            score = left[start+lo] + right[start+hi]
            if score > null and line and line == owners[hi][0]:
                alternatives.add(line)
            if score > best:
                winner = (lo, hi)
                best, tied = score, False
            elif score == best:
                tied = True
    lo, hi = winner
    line, first = owners[lo]
    endline, last = owners[hi]
    if best <= null:
        reason = 'null'
    elif tied:
        reason = 'tie'
    elif line != endline:
        reason = 'crossing'
    elif not line:
        reason = 'title'
    elif not any(meaningful[lo:hi+1]):
        reason = 'empty'
    else:
        reason = 'span'
    return dict(reason=reason, span=[line, first, last] if reason == 'span' else [],
                margin=round(best-null, 6), positive_rows=sorted(alternatives))


def assess(reader, question, title, lines):
    start = clock()
    def time_ms():
        return round((clock()-start)*1000, 3)

    calls = {}
    def read(name, rows):
        before = clock()
        vote = reader(question, title, rows)
        calls[name] = dict(**vote, elapsed_ms=round((clock()-before)*1000, 3), wall_ms=time_ms())
        return vote

    check(len(lines) == len(set(lines)) == 5)
    rows = list(enumerate(lines, 1))
    a = read('full', rows)
    b = read('reverse', rows[::-1])
    direct = a['span'][0] if a['span'] else 0
    reverse = b['span'][0] if b['span'] else 0
    stable = direct if direct and a['span'] == b['span'] else 0
    unique = stable if stable and a['positive_rows'] == b['positive_rows'] == [stable] else 0
    verified = 0
    if unique:
        remaining = [(i, s) for i, s in rows if i != unique]
        c = read('drop', remaining)
        d = read('drop_reverse', remaining[::-1])
        if c['reason'] == d['reason'] == 'null':
            verified = unique
    return dict(ms=time_ms(), calls=calls, predictions=dict(direct=direct, reverse=reverse,
                stable=stable, unique=unique, verified=verified))
