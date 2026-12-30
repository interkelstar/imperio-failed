"""Separate early tool prefixes without introducing a second speech grammar."""
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from dispatch_audit import SAMPLES, OTHER, CASES, NEW
import desk_intent as api
from desk_engine import Engine

RENAME = {
    'next':'RightOneTab', 'previous':'LeftOneTab', 'first':'FirstTab', 'last':'LastTab',
    'down':'DownScroll', 'up':'UpScroll', 'top':'TopOfPage', 'bottom':'BottomOfPage'
}


def alternative():
    names = {**api.BROWSER_NAMES, **RENAME}
    tools = {names.get(op, name): op for name,op in api.TOOLS.items()}
    prime = api.PRIME
    for op, value in RENAME.items():
        prime = prime.replace(api.BROWSER_NAMES.get(op,api.NAMES[op]), value)
    rule = api.GRAMMAR.split('op ::=')[0]+'op ::= '+api.choices(tools)
    return dict(BROWSER_NAMES=names, BROWSER_TOOLS=tools, BROWSER_RULE=rule, PRIME=prime)


def compare():
    with Engine() as e:
        for label, attributes in [('current',{}),('distinct',alternative())]:
            with patch.multiple(api,**(attributes or {'PRIME':api.PRIME})):
                e.prime(api.PRIME)
                for group,cases in [('held', SAMPLES), ('ordered', CASES), ('new',NEW),
                                    ('negative',[(q,'Wait') for q,t in OTHER if not t])]:
                    count = 0
                    times, finish = [], []
                    for n,(q, expected) in enumerate(cases):
                        t = clock()
                        generated = []
                        def first(ops):
                            if not generated:
                                generated.append(round((clock()-t)*1000))
                        result = api.plan(e,q,progress=first,context=api.BROWSER,location='none')
                        raw = ' '.join(api.NAMES[o.op] for o in result)
                        times.append(generated[0])
                        finish.append(e.ms)
                        if raw == expected or expected == 'Wait' and raw == 'Stop':
                            count+=1
                        else:
                            print(label,group,n,expected,'got',raw,flush=True)
                    print('summary',label,group,count,len(cases),median(times),median(finish),flush=True)


if __name__ == '__main__':
    compare()
