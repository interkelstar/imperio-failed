"""Counterfactual replay of the current lexical veto on published first exposures."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
RUNS = (
    ('0.2.1', 'portability', '1798427937875655700',
     'a52a8f07262cabd2c96a1a02b235f65180a9f18f9d58b4edfb39a0176478638e'),
    ('0.2.2', 'conversation', '1798430287493193000',
     '3b603086a50d21d34610b74c0629a120d3a2feed3b3ebc2f76e88acf7dff8b57'),
    ('0.2.3', 'continuity_holdout', '1798433028019654300',
     '62177b38cf60703bcc72c81a1aca8a05c6b5c57b60be4111a3f1e61a3538da9b'),
    ('0.2.4', 'flow_holdout', '1798435722184183200',
     '87b17b1f371ccb525281ed437caaadffcaf45ed3c501e26492c43794daf19b1d'),
    ('0.2.6', 'transfer_holdout', '1798438851416284900',
     '31b5697be8da39a6a1f2cab192d17cb9d5cf35efee524396cb61c4dcd01a5ad9'),
    ('0.2.7', 'native_holdout', '1798442736925000000',
     '784107ff1e8168f62074e7fb2779c834ca0c7957400e0f3f7a13ee6eea434082'),
    ('0.2.8', 'terminal_holdout', '1798444716210181700',
     '7f8d5a01a0496ed223ca2377f5b7f6e7fd4198fbf363601b33ee9103c9eb5821'),
    ('0.2.9', 'session_holdout', '1798446304712389600',
     '34d36e6b28f7701e7697a801d7ec8bbda4573aba8c7bc5f3e1eba920931f2b2c'),
    ('0.2.10', 'link_holdout', '1798447900681267100',
     '8063df082c09b2ee4870357ec70cba6907dd84065106d014478e3f09ab70e8c7'),
    ('0.2.11', 'orbit_holdout', '1798450297911468300',
     '875569686fa29505095971ef62c585b36fa043ef0bf0794295b1ba6b70479435'),
    ('0.2.12', 'arbor_holdout', '1798453293301889100',
     'ed0c6a19f940469a7d6429546ef67ac86b698ca8a14a8d0c19fb5ee10b802c06'),
)


def projection():
    """Execute only the four pure definitions, without importing a desktop component."""
    path = ROOT/'src/desk_session.py'
    module = ast.parse(path.read_text('utf8'))
    names = {'automatic_text', 'freeze', 'caution', 'embedded_text'}
    module.body = [f for f in module.body if isinstance(f, ast.FunctionDef) and f.name in names]
    if {f.name for f in module.body} != names or len(module.body) != len(names):
        raise ValueError('Unexpected lexical API')
    version = sha256(ast.dump(module).encode()).hexdigest()
    namespace = {'__builtins__': {'any': any, 'str': str}}
    exec(compile(module, str(path), 'exec'), namespace)
    return namespace['freeze'], namespace['automatic_text'], version


freeze, clean, version = projection()


def grows(old, final):
    # A formerly isolated trailing guard is now part of a longer word.
    # This can also happen to an ordinary partial word without any ASR error.
    start, end = old.casefold(), final.casefold()
    return bool(start and freeze(start.split()[-1]) and end.startswith(start)
                and end[len(start):len(start)+1].isalpha())


def literal_join(reference, final):
    # Stricter than prefix growth. The next reference word must survive intact.
    parts = re.findall(r'[^\W_]+', reference.casefold())
    output = set(re.findall(r'[^\W_]+', final.casefold()))
    return any(freeze(a) and a+b in output for a,b in zip(parts, parts[1:]))


def protected_words(text):
    # Keep the actual veto's punctuation behavior before normalizing for identity.
    return {word for token in text.split() if freeze(token)
            for word in re.findall(r'[^\W_]+', token.casefold())}


def score(row):
    speech = [(clean(v[0]), v[1]) for _,kind,v in row.get('events', ()) if kind == 'speech']
    if not speech:
        if row.get('kind') == 'dependency':
            return Counter(skipped=1)
        raise ValueError('Missing transcript')
    if not speech[-1][1] or not row['full_audio']:
        raise ValueError('Incomplete speech')
    ref = clean(' '.join(row['case']['phrase']))
    final = speech[-1][0]
    live = [s for s, sealed in speech if not sealed]
    flags = [s for s in live if freeze(s)]
    absent = not freeze(final)
    # A text ending in a fragment is insufficient to identify a closed
    # lexical word. A following token or the final seal supplies a boundary.
    first = next(s.split()[0] for s, sealed in speech if s and (sealed or len(s.split()) > 1))
    first_ref = freeze(ref.split()[0])
    guarded = freeze(ref)
    last = speech[-2][0] if len(speech) > 1 and not speech[-2][1] else ''
    lost_words = protected_words(ref) - protected_words(final)
    absent_words = lost_words - set().union(*(protected_words(s) for s in live))
    result = Counter(n=1, seals=sum(int(sealed) for _,sealed in speech),
                     ref=guarded, opening=first_ref, opening_missed=first_ref and not freeze(first),
                     no_mid=guarded and not flags, missing=guarded and absent,
                     no_mid_closed=guarded and not any(freeze(' '.join(s.split()[:-1])) for s in live),
                     never=guarded and absent and not flags, added=not guarded and not absent,
                     lost_word=bool(lost_words), never_word=bool(absent_words),
                     any_loss=absent and bool(flags), last_loss=absent and freeze(last),
                     growth=absent and any(grows(s, final) for s in flags),
                     last_growth=absent and grows(last, final),
                     exact_join=guarded and absent and literal_join(ref, final))
    if result['any_loss'] or result['missing'] or lost_words:
        guarded_ms = [t for t,k,v in row['events'] if k == 'speech' and not v[1] and freeze(clean(v[0]))]
        print('  ', row['case']['key'], 'positive', bool(row['case']['transitions']),
              'historical pass', row['ok'], 'external route', bool(row['route']),
              'first live guard from speech end', round(guarded_ms[0]-row['speech_end'],2) if guarded_ms else None,
              'current projection', [key for key,v in result.items() if v and key not in ('n','seals')])
    return result


def main():
    print('Lexical AST SHA-256', version)
    totals = Counter()
    for release, group, stamp, digest in RUNS:
        path = ROOT/'bench'/group/'evidence'/f'trial-{stamp}.jsonl'
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f'Journal mismatch for {release}')
        rows = [json.loads(line) for line in data.splitlines()]
        counts = Counter()
        print(release, group)
        for row in rows:
            counts.update(score(row))
        print('  ', dict(counts))
        totals.update(counts)
    print('Total', dict(totals))


if __name__ == '__main__':
    main()
