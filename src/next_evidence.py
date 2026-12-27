"""Print Markdown for all saved synthetic acceptance attempts in the selected runs."""
import argparse
from html import escape
import json
from pathlib import Path
import re
import sys


LOCAL = Path(__file__).resolve().parents[1] / '.local'


def sources():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='*', default=['dev'],
                        help='dev, holdout or specific next_accept JSON paths under .local')
    paths = {}
    for arg in parser.parse_args().runs:
        suite = arg in ('dev', 'holdout', 'blind')
        matches = sorted(LOCAL.glob(f'next-{arg}-*.json')) if suite else [Path(arg)]
        if not matches:
            parser.error(f'No saved {arg} runs')
        for path in matches:
            path = path.resolve()
            if (path.parent != LOCAL or not path.is_file()
                    or not re.fullmatch(r'next-(dev|holdout|blind)-\d+\.json', path.name)):
                parser.error(f'Expected a next_accept run under .local, got {arg}')
            paths[path] = json.loads(path.read_text(encoding='utf-8'))
    return paths


def cell(value):
    if value is None or value == '':
        return '—'
    return escape(' '.join(str(value).split()), quote=False).replace('|', '&#124;')


def table(title, header, rows):
    print(f'\n## {title}\n')
    print('|', ' | '.join(header), '|')
    print('|', ' | '.join('---' for _ in header), '|')
    for row in rows:
        print('|', ' | '.join(map(cell, row)), '|')


def observed(row):
    states = row.get('observations')
    if not states:
        return 'unobserved'
    first, last = states[0], states[-1]
    route = []
    for state in states:
        if not route or route[-1] != state['selected']:
            route.append(state['selected'])
    result = [' → '.join(str(i+1) for i in route)]
    if any(s['count'] != first['count'] for s in states):
        result.append(f"tabs {first['count']} → {last['count']}")
    goal = row['request']['goal']
    if first['y'] != last['y'] or goal in ('bottom', 'repeat', 'nudge', 'section'):
        result.append(f"{first['y']} → {last['y']}/{last['max_y']} px")
        if last.get('percent') is not None:
            result.append(f"{last['percent']:.2f}%")
    if last['visible']:
        result.append(' / '.join(dict.fromkeys(last['visible'])))
    return ' · '.join(result)


def render(runs):
    summaries, attempts, decisions, options = [], [], [], {}
    for run, (path, data) in enumerate(runs.items(), 1):
        rows = data['attempts']
        flags = ['sources changed'] if data.get('changed_during_run') else []
        if 'counts' not in data:
            flags.append('partial')
        totals = [sum(int(r.get(k, 0)) for r in rows) for k in
                  ('ok', 'miss', 'wrong', 'extra', 'asked', 'refused')]
        summaries.append((run, path.name, len(rows), *totals,
                          sum(bool(r.get('faults')) for r in rows), ', '.join(flags)))
        for index, row in enumerate(rows, 1):
            ref = f'{run}.{index}'
            result = ['pass' if row['ok'] else 'fail']
            result.extend(k for k in ('miss', 'wrong', 'extra', 'timed_out', 'disabled', 'early')
                          if row.get(k))
            faults = [*row.get('faults', []), row.get('error'), row.get('inconclusive')]
            attempts.append((ref, row['id'], ' / '.join(row['request']['parts']),
                             ', '.join(result), row.get('status'), observed(row),
                             row.get('latency_ms'), ', '.join(str(f) for f in faults if f)))
            number = 0
            for time_ms, event, d in row.get('events', []):
                if event != 'decision':
                    continue
                number += 1
                labels = tuple(d.get('options') or ())
                key = options.setdefault(labels, len(options)+1) if labels else None
                decisions.append((f'{ref}.{number}', time_ms, d.get('stage'), d.get('speech'),
                                  key, d.get('choice'), d.get('status'), d.get('ms')))

    print('# Synthetic browser acceptance\n')
    print('Attempt IDs identify the run and activation. Decision IDs add the event sequence. '
          'Tabs are numbered from one. Latency runs from the end of the first spoken part '
          'to the first independently observed change. Early means that change occurred before '
          'the last spoken part ended. Times are in milliseconds.')
    table('Runs', ['Run', 'Source', 'Total', 'Pass', 'Miss', 'Wrong', 'Extra', 'Ask',
                   'Refuse', 'Audio faults', 'Notes'], summaries)
    table('Attempts', ['ID', 'Case', 'Synthetic speech', 'Result', 'Status',
                       'Observed tabs, scroll and visible text', 'Latency', 'Faults'], attempts)
    table('Decisions', ['ID', 'At', 'Stage', 'Recognized speech', 'Set', 'Choice',
                        'Status', 'Inference'], decisions)
    table('Options in model order', ['Set', 'Options'],
          ((key, ' · '.join(labels)) for labels, key in options.items()))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    render(sources())
