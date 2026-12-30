"""Synthetic visible facts only. Never opens a desktop or calls an actuator."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
try:
    from candidate import Page, read
finally:
    sys.path.pop(0)


def require(flag):
    if not flag:
        raise ValueError('Invalid synthetic input')


def file(path, pin=None):
    raw = path.read_bytes()
    if pin:
        require(hashlib.sha256(raw).hexdigest()==pin)
    return raw


def public(folder, pin, reference):
    sys.path.insert(0,str(HERE.parent/'fact_dispatch'))
    try:
        import pages
        import read as diagnostic
    finally:
        sys.path.pop(0)
    require(Path(diagnostic.__file__).resolve()==HERE.parent/'fact_dispatch/read.py')
    _,_,fixtures = pages.archives()
    folder = folder.resolve(strict=True)
    require(folder.parent==ROOT/'.local' and folder.name.startswith('fact-dispatch-'))
    meta = json.loads(file(folder/'manifest.json',pin))
    diagnostic.audit(folder,fixtures)
    raw = file(folder/'rows.jsonl',meta['files']['rows.jsonl'])
    rows = list(map(json.loads,raw.splitlines()))
    require([(r['key'],r['mode']) for r in rows]==pages.PLAN)
    for r in rows:
        mode,key = r['mode'],r['key']
        fixture = fixtures[key]
        spec = pages.layout(fixture,key,mode)
        require(spec==r['scene'])
        page = Page(spec['title'],tuple(t['name'] for t in spec['items']
                                        if t['visible'] and t['role']=='Text'))
        answer = 0
        if mode in ('original','reverse'):
            line = pages.GOLD[key][1]
            require(page.lines.count(line)==1)
            answer = page.lines.index(line)+1
        final = r['speech'][-1]['value']
        require(final['sealed'] and not r['faults'] and not r['timeout'])
        if reference:
            words = fixture['words']
        elif (final['lost_guard'] or final['quoted'] or final['alternate']
              or final['epoch']!=r['epoch']):
            words = ''
        else:
            words = final['words']
        yield key,mode,words,page,answer


def independent(pin):
    path = ROOT/'.local/page-reader-reserve-01.jsonl'
    raw = file(path,pin)
    require(raw.endswith(b'\n') and b'\r' not in raw and len(raw)<262144)
    rows = list(map(json.loads,raw.decode('utf8').splitlines()))
    require(sorted(r['id'] for r in rows)==list(range(1,61)))
    require(Counter(r['group'] for r in rows)==dict(fact=20,competitor=10,missing=10,report=10,other=10))
    require(len({r['speech'] for r in rows})==60)
    for r in rows:
        require(set(r)=={'id','group','speech','title','lines','answer'})
        g,lines,a = r['group'],r['lines'],r['answer']
        require(len(lines)==len(set(lines))==5 and all(0<len(v)<=145 for v in lines))
        require(type(a) is int and 0<=a<=5 and bool(a)==(g in ('fact','competitor')))
        require(0<len(r['speech'].split())<=36)
        yield r['id'],g,r['speech'],Page(r['title'],tuple(lines)),a


def result(history, gold):
    guess = history[-1]['index'] if history[-1]['stage']=='verified' else 0
    return ('hit' if guess else 'blocked') if guess==gold else 'wrong' if guess else 'miss'


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--public',type=Path)
    modes.add_argument('--independent',action='store_true')
    parser.add_argument('--pin',required=True)
    parser.add_argument('--reference', action='store_true')
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.utf8_mode)
    require(len(args.pin)==64 and not (args.independent and args.reference))
    rows = list(independent(args.pin) if args.independent else public(args.public,args.pin,args.reference))
    print(json.dumps(dict(inputs=args.pin,count=len(rows),reference=args.reference,
                          candidate=hashlib.sha256(file(HERE/'candidate.py')).hexdigest())),flush=True)
    if not args.live:
        return
    sys.path.insert(0,str(HERE.parent/'effects'))
    try:
        import runtime
    finally:
        sys.path.pop(0)
    require(Path(runtime.__file__).resolve()==HERE.parent/'effects/runtime.py')
    results = []
    with runtime.worker(True) as (engine,current):
        import desk_intent
        from desk_session import embedded_text
        for key,kind,words,page,answer in rows:
            current()
            if not words or embedded_text(words):
                history = [dict(stage='guarded',index=0,ms=0)]
            else:
                history = read(engine,words,page,current,intent=desk_intent)
            record = dict(key=key,group=kind,history=history,result=result(history,answer),
                          expected=answer,ms=history[-1]['ms'])
            print(json.dumps(record),flush=True)
            results.append(record)
            engine.forget()
    summary = {k:dict(Counter(r['result'] for r in results if r['group']==k))
               for k in sorted({r['group'] for r in results})}
    print(json.dumps(dict(complete=True,summary=summary,median_ms=median(r['ms'] for r in results))))


if __name__=='__main__':
    main()
