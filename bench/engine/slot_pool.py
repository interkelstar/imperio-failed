"""Time independent policy checks with a fixed memory pool. Synthetic data only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter as clock
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from external_source import (load, automatic_text, BenchEngine, PRIME, watch, live, LAB)
import desk_intent as api
import psutil


def ms(t):
    return round(1000*(clock()-t),2)


def prefix_of(check):
    prefixes=[]
    class Mock:
        def ask(self, prompt, *args, **kwargs):
            prefixes.append(prompt.split('"UNIQUE"')[0])
            return 'X'
    check(Mock(),'UNIQUE',live)
    prefix,=prefixes
    assert prefix and 'UNIQUE' not in prefix
    return prefix


def instructions():
    return (api.WITHDRAWAL, api.BYLINE, api.INQUIRY, api.ANSWER_PROMPT, api.LINE_PROOF,
            api.CURRENT_FACT, api.AFTER_QUESTION, api.DOCUMENT_POSITION,
            prefix_of(api.requests_evidence), prefix_of(api.research_scope))


class Subject(BenchEngine):
    def _check_prefixes(self):
        if self.mode=='runtime':
            return super()._check_prefixes()
        return {3:api.AFTER_VISIT,4:api.SCROLL_SOURCE}

    def __init__(self, mode):
        self.mode=mode
        self.extra = dict(enumerate(instructions(),5)) if mode=='pool' else {}
        self.pending=set(self.extra)
        self.trace=[]
        if mode=='runtime':
            super().__init__('vulkan','e4')
            return
        popen=subprocess.Popen
        def launch(args,**kw):
            cmd=list(args)
            assert Path(cmd[0]).name=='llama-server.exe' and '--offline' in cmd
            assert cmd[cmd.index('--parallel')+1]=='5' and cmd[cmd.index('--ctx-size')+1]=='20480'
            if self.extra:
                cmd[cmd.index('--parallel')+1]=str(5+len(self.extra))
                cmd.extend(['--kv-unified','--kv-unified-per-slot','4096'])
            return popen(cmd,**kw)
        with patch.object(subprocess,'Popen',launch):
            super().__init__('vulkan','e4')

    def _request(self,conn,method,path,body):
        if path=='/completion' and body.get('stream'):
            slot=self.logical
            for k, ins in self.extra.items():
                if body['prompt'].startswith(self._head+ins):
                    assert slot in (1,2)
                    self.pending.add(k)
                    body=dict(body,id_slot=k)
                    break
            self.trace.append(dict(digest=checksum(dict(body,id_slot=slot)),slot=body['id_slot']))
        return super()._request(conn,method,path,body)

    def _restore(self,prefix):
        super()._restore(prefix)
        assert prefix==PRIME
        for slot in sorted(self.pending):
            result=self._post('POST','/completion',dict(prompt=self._head+self.extra[slot],
                n_predict=1,temperature=0,id_slot=slot,cache_prompt=True),timeout=20)
            if not result.get('stop') or result.get('truncated'):
                raise RuntimeError('Incomplete restoration')
        self.pending.clear()

    def ask(self,prompt,*args,**kw):
        self.logical=kw.get('slot',0)
        answer=super().ask(prompt,*args,**kw)
        self.trace[-1].update(answer=checksum(answer),ms=self.ms,ttft=self.ttft_ms,**self.usage)
        return answer


def checksum(value):
    return sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def emit(out,**kw):
    print(json.dumps(kw),file=out,flush=True)


def tasks():
    data=load(HERE/'reading_cases.py','dbc72cd68b34eba51f6dd06bdd94bb0a0b3fe14ccd06eacaca1266e0003e646d',60)
    pairs=['Перейди на предыдущую вкладку и опустись в конец',
           'Мне надо на первую вкладку, а на ней сразу к самому верху',
           'Смести страницу чуть ниже',
           'Вернись к последней вкладке, ты меня слышишь']
    for i,words in enumerate(pairs):
        yield 'action',(words,)
        yield 'read',data[i][1:4]


def trial(engine,kind,data):
    words=automatic_text(data[0])
    engine.trace=[]
    t=clock()
    api.plan(engine,words,current=live,context=api.BROWSER,location='none')
    if kind=='read':
        title,line=data[1:]
        api.passive_request(engine,words,live)
        api.requests_evidence(engine,words,live)
        api.research_scope(engine,words,live)
        api.source_permits(engine,words,title,live)
        api.line_permits(engine,words,title,line,live)
        api.inquiry_conflict(engine,words,live)
    else:
        api.attribution_conflict(engine,words,live)
        api.withdrawal_conflict(engine,words,live)
        api.visit_question(engine,words,live)
        api.visit_position(engine,words,live)
    active=ms(t)
    start=clock()
    calls=engine.trace
    engine.forget()
    assert not engine.pending
    return dict(kind=kind,active=active,reset=ms(start),total=ms(t),calls=calls,
                signature=checksum([(c['digest'],c['answer']) for c in calls]))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('order',choices=['pool','mirror','runtime'])
    parser.add_argument('--baseline',type=Path)
    args=parser.parse_args()
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    from win32event import CreateMutex
    import win32api
    owner=CreateMutex(None,False,r'Local\ImperioVoice_1')
    if win32api.GetLastError()==183:
        raise RuntimeError('Other input owner')
    name=LAB/f'pool-{int(clock()*1000)}.jsonl'
    print(name,flush=True)
    reference={}
    if args.order=='runtime':
        baseline=args.baseline.read_bytes()
        assert sha256(baseline).hexdigest()=='bb8c6434e99d3426c0043a408e07a8f5731d245c01e8cbdfd97d67ea95373d14'
        reference={r['i']:r['signature'] for r in map(json.loads,baseline.splitlines())
                   if r['index']==0 and 'i' in r}
        expected={r['i']:[c['slot'] for c in r['calls']] for r in map(json.loads,baseline.splitlines())
                  if r['index']==1 and 'i' in r}
        assert len(reference)==8
    schedule=['base','pool','pool','base'] if args.order=='mirror' else [args.order]
    with name.open('x') as out:
        for index,arm in enumerate(schedule):
            if any(p.info['name'].lower() in ('llama-server.exe','flm.exe','imperio.exe')
                   for p in psutil.process_iter(['name']) if p.info['name']):
                raise RuntimeError('Concurrent model')
            t=clock()
            info={}
            with Subject(arm) as e, watch(e,info):
                startup=ms(t)
                t=clock()
                e.prime(PRIME)
                prime=ms(t)
                slots=e._post('GET','/slots')
                sizes=[slot['n_ctx'] for slot in slots]
                assert len(sizes)==3+len(e._checks)+len(e.extra) and min(sizes)>=4096, sizes
                emit(out,arm=arm,index=index,load=startup,prime=prime,slots=sizes)
                print(arm,'load',startup,'prime',prime,'contexts',sizes,flush=True)
                for i,(tag,data) in enumerate(tasks()):
                    row=trial(e,tag,data)
                    same=reference.setdefault(i,row['signature'])==row['signature']
                    emit(out,arm=arm,index=index,i=i,same=same,**row)
                    print(arm,i,tag,same,row['active'],row['reset'],
                        [c['cache_n'] for c in row['calls']],flush=True)
                    if arm=='runtime':
                        assert same and not e._used and not e._screen
                        assert [c['slot'] for c in row['calls']]==expected[i]
                    if args.order=='pool' and i==1:
                        break
            emit(out,arm=arm,index=index,resources=info)
            print(arm,info,flush=True)
            assert info['samples'] and not info['unexpected']
    owner.Close()


if __name__=='__main__':
    main()
