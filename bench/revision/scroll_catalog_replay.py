"""Published installed 0.2.9 incident, separate from the independent cases.

Use the final recognized speech and the archived foreground selection and
order. Names are the stable title labels in session_holdout/briefs.py.
The inactive documents' numerical test counters were never logged. This
replay omits all counters and makes no claim of byte-identical UIA names.
"""
from hashlib import sha256
import json
from pathlib import Path


NAMES = {
    'home': 'Музыкальный центр',
    'studio': 'Курсы звукозаписи',
    'hall': 'Репетиционные залы',
    'loan': 'Прокат инструментов',
    'sing': 'Школа вокала',
}


def published():
    folder = Path(__file__).resolve().parents[1] / 'session_holdout' / 'evidence'
    data = (folder / 'trial-1798446304712389600.jsonl').read_bytes()
    if sha256(data).hexdigest() != '34d36e6b28f7701e7697a801d7ec8bbda4573aba8c7bc5f3e1eba920931f2b2c':
        raise ValueError('Unexpected trial journal')
    row, = (r for r in map(json.loads, data.splitlines()) if r['case']['key'] == 'b137')
    speech, = (payload[0] for _, event, payload in row['events'] if event == 'speech' and payload[1])
    before = row['before']
    if (row['case']['transitions'] != ['loan', 'down'] or before['key'] != 'home'
            or row['sent'] != ['down'] or row['after']['key'] != 'home'
            or row['after']['y'] <= before['y']):
        raise ValueError('Unexpected incident')
    titles = tuple(NAMES[key] for key in before['order'])
    return 'b137', 'published', speech, titles, before['order'].index(before['key']), 'VETO'


INCIDENT = (published(),)
