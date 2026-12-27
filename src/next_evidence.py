"""Print Markdown for all saved synthetic acceptance attempts in the selected runs."""
import argparse
from html import escape
import json
from pathlib import Path
import re
from statistics import median
import sys


LOCAL = Path(__file__).resolve().parents[1] / '.local'
SUITES = ('dev', 'holdout', 'blind', 'replay', 'transfer', 'flow', 'novel', 'field', 'fresh', 'guides')


def sources():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', nargs='*', default=['dev'],
                        help='Suite names or specific next_accept JSON paths under .local')
    paths = {}
    for arg in parser.parse_args().runs:
        suite = arg in SUITES
        matches = sorted(LOCAL.glob(f'next-{arg}-*.json')) if suite else [Path(arg)]
        if not matches:
            parser.error(f'No saved {arg} runs')
        for path in matches:
            path = path.resolve()
            if (path.parent != LOCAL or not path.is_file()
                    or not re.fullmatch(r'next-(' + '|'.join(SUITES) + r')-\d+\.json', path.name)):
                parser.error(f'Expected a next_accept run under .local, got {arg}')
            paths[path] = json.loads(path.read_text(encoding='utf-8'))
    # Keep historical run and option references stable when a new suite
    # is appended. Each filename ends with the run's nanosecond timestamp.
    return dict(sorted(paths.items(), key=lambda item: int(item[0].stem.rsplit('-', 1)[1])))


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
    summaries, attempts, decisions, options, timings = [], [], [], {}, []
    chains = []
    versions = []
    for run, (path, data) in enumerate(runs.items(), 1):
        rows = data['attempts']
        hashes = data.get('fingerprints', {})
        changes = [r['latency_ms'] for r in rows if r.get('ok') and r.get('latency_ms') is not None]
        stats = (min(changes), median(changes), max(changes)) if changes else (None, None, None)
        versions.append((run, hashes.get('next_core.py', '')[:12], hashes.get('next_plan.py', '')[:12],
                         len(changes), *stats))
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
            if 'goal_latency_ms' in row:
                timings.append((ref, row.get('first_voiced_end'), row.get('voiced_end'),
                                row.get('latency_ms'), row['goal_latency_ms'],
                                row.get('replacement_latency_ms'), row.get('ended')))
            if row['request']['goal'] == 'chain' and 'voiced_end' in row:
                def event_time(kind):
                    return next((t for t, k, _ in row['events'] if k == kind), None)
                origin = row['first_voiced_end']
                last = row['voiced_end']
                first, goal = row.get('latency_ms'), row['goal_latency_ms']
                gap = row['request']['gap_ms'] if len(row['request']['parts']) > 1 else 'single'
                chains.append((ref, gap, event_time('draft'), event_time('sealed'),
                               row.get('first_caption_ms'), origin + first if first is not None else None,
                               last, origin + goal - last if goal is not None else None))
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
    if timings:
        print('\nThe first and last speech endpoints and session end are measured from activation. '
              'First change and requested target are measured from the first speech endpoint. '
              'Replacement is measured from the last endpoint for multipart speech. '
              'An observed tab alone never counts as a requested section. A dash means '
              'no such change was expected or verified. New runs only.')
        table('Visible timing', ['ID', 'First end', 'Last end', 'First change',
                                 'Requested target', 'Replacement', 'Session end'], timings)
    if chains:
        print('\nFor coordinated requests, draft through last voice are absolute milliseconds '
              'from activation. The final delay is relative to the last voiced sample. '
              'A caption change cannot substitute for an early UIA observation.')
        table('Continuous speech', ['ID', 'Gap', 'First draft', 'Sealed', 'Win32 title',
                                    'UIA change', 'Last voice', 'Bottom delay'], chains)
    table('Decisions', ['ID', 'At', 'Stage', 'Recognized speech', 'Set', 'Choice',
                        'Status', 'Inference'], decisions)
    table('Options in model order', ['Set', 'Options'],
          ((key, ' · '.join(labels)) for labels, key in options.items()))
    table('Code hashes and latency for successful changes',
          ['Run', 'Session SHA-256 prefix', 'Planner SHA-256 prefix', 'Changes', 'Min', 'Median', 'Max'],
          versions)


def stress():
    trials, interruptions, files = [], [], []
    for path in sorted(LOCAL.glob('next-stress-*.jsonl')):
        if not re.fullmatch(r'next-stress-\d+\.jsonl', path.name):
            continue
        files.append(path.name)
        number = len(files)
        for line in path.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            if 'outcome' in row:
                maxima = row['maxima']
                trials.append((number, row['group'], row['n'], row['mode'], row['heard'],
                               row['target'], row['outcome'], row['status'], row['fault'] or row['error'],
                               row['first_visible_after_voice_ms'], row['before'], row['after'],
                               maxima.get('age_ms'), maxima.get('depth')))
            elif 'passed' in row:
                interruptions.append((number, row['group'], row.get('injected', row.get('presses')),
                                      row.get('detected'), row['passed']))
    if not files:
        return
    print('\n## Stress test conventions\n')
    print('A separate series uses the default guides. States contain the zero-based selected tab, '
          'tab count and scroll position. Delay starts at the last voiced sample. '
          'Recovery follows a deliberate fault.')
    table('Stress sources', ['Run', 'Source'], enumerate(files, 1))
    table('Stress trials', ['Run', 'Group', '#', 'Gesture', 'Recognition', 'Goal', 'Outcome',
                            'Status', 'Fault', 'Delay', 'Before', 'After', 'Max age', 'Depth'], trials)
    table('Induced interruptions', ['Run', 'Type', 'Injected or count', 'Detected', 'Passed'],
          interruptions)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    render(sources())
    stress()
