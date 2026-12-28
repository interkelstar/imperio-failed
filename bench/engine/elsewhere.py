"""Can a separate, negative source check reject a wrong-page reader?

Development only. All decisions use speech alone. No screen data, action or
ability to display anything. Keep the existing primary authority unchanged.
"""
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
sys.path.insert(0,str(Path(__file__).parent))
from foreground import (BenchEngine, LAB, watch, PRIME, inquiry, live, load, quoted)
from first_report import collect


CHECKS = [
    """Выясни, откуда собеседнику нужны сведения. Требуется ли что-то помимо уже видимого текста? Учитывай только содержание просьбы. Не придумывай, где находится ответ.
A = источник не назван или только то, что сейчас перед глазами. Нужен сам факт.
B = требуется конкретный источник в другом месте, переход, дополнительные действия, инструкция, объяснение способа или сопоставление разных источников.
Фраза: """,
    """Can this be answered by quoting the text immediately in front of the user? Reject if a particular source is specified unless the speaker identifies it as the current one. Reject operations, instructions on how to perform an operation and requests to go somewhere else. For an ordinary question with no source specified, assume the current screen.
A = a fact requested from the current screen or no source specified.
B = any other situation.
User: """,
]


def run(mode, path, digest):
    if mode=='historical':
        records=[dict(group=g,words=w,context=True,both=True) for g,w in collect()[0]]
    elif mode=='prior':
        data = json.loads(path.read_bytes())
        assert data['metrics']['digest']==digest and data['metrics']['model']=='e4'
        records=data['rows']
    elif mode!='independent':
        raise ValueError(mode)
    info={}
    with BenchEngine('vulkan','e4') as e:
        with watch(e,info):
            e.prime(PRIME)
            if mode=='independent':
                records=inquiry(e,load(path,digest,80))
            for n,prompt in enumerate(CHECKS):
                elapsed=[]
                for r in records:
                    start=clock()
                    text=prompt+quoted(r['words'])+('\nОтвет:' if not n else '\nAnswer:')
                    r['origin'+str(n)] = e.ask(text,1,grammar='root ::= "A" | "B"',slot=2,current=live)=='A'
                    elapsed.append(1000*(clock()-start))
                print('median',n,median(elapsed),flush=True)
            e.forget()
    for r in records:
        r['joint']=r['origin0'] and r['origin1']
    for group in dict.fromkeys(r['group'] for r in records):
        sample=[r for r in records if r['group']==group]
        print(group, len(sample), [(variant, source, sum(r[source] and r[variant] for r in sample))
             for variant in ('context','both') for source in ('origin0','origin1','joint')])
    print(info)
    assert info['samples'] and not info['unexpected']
    output = LAB/f'scope-{mode}-{int(clock()*1000)}.json'
    with output.open('x',encoding='utf-8') as stream:
        json.dump(dict(metrics=info,rows=records,digest=digest),stream,ensure_ascii=False)
    print(output.name)


if __name__ == '__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    run(sys.argv[1], Path(sys.argv[2]), sys.argv[3])
