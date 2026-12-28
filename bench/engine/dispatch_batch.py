"""Can a single bounded burst reduce admission and retirement costs?

Synthetic text from the prior development corpus only. No UI, speech
decoder or cross-revision reuse. The runtime supplies the request bytes.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from threading import Barrier
from time import perf_counter as clock
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_pool import api, checksum, watch, LAB, ms, psutil, live, BenchEngine
from revisions import REVISIONS
from desk_engine import Engine


@contextmanager
def owner():
    from win32event import CreateMutex
    import win32api
    mutex=CreateMutex(None,False,r'Local\ImperioVoice_1')
    try:
        if win32api.GetLastError()==183 or any(
                p.info['name'].lower() in ('llama-server.exe','llama-app.exe','flm.exe','imperio.exe')
                for p in psutil.process_iter(['name']) if p.info['name']):
            raise RuntimeError('Another active host')
        yield
    finally:
        mutex.Close()


class Capture(Engine):
    """Reuse the actual codecs, bias construction, slot dispatch and grammar."""
    def _launch(self,*_):
        self._checks=self._check_prefixes()
        self._head,self._tail='<|turn>user\n','<turn|>\n<|turn>model\n'
        self._reserve_public()
        self.bodies={}

    def _receive(self,body,epoch,replies,abandon):
        slot=body['id_slot']
        self.bodies[slot]=body
        replies.put({0:'Wait"]',2:'B',5:'A'}[slot])
        replies.put({})


def collect(words):
    with Capture('vulkan') as c:
        api.plan(c,words,current=live,context=api.BROWSER,location='none')
        assert api.attribution_conflict(c,words,live) and api.withdrawal_conflict(c,words,live)
        p,s,w=c.bodies.values()
        assert tuple(c.bodies)==(0,2,5)
        assert p['grammar']==api.BROWSER_RULE and 'logit_bias' not in p
        assert s['logit_bias']==[['A',4.596]] and w['logit_bias']==[['B',4.596]]
        assert p['prompt'].endswith(c._tail+'["')
        return c.bodies


def read(e,q,origin,barrier):
    conn=e._connect(20)
    try:
        barrier.wait(4)
        parts=[]
        with e._request(conn,'POST','/completion',q) as response:
            while True:
                line=response.readline(262144)
                assert line and line.endswith(b'\n')
                if not line.startswith(b'data:'):
                    continue
                reply=json.loads(line[5:])
                assert not reply.get('error') and not reply.get('truncated')
                # The native server marks intermediate pieces as unassigned.
                # Require the explicit worker identity on the terminal receipt.
                assert (reply['id_slot']==q['id_slot'] or
                        not reply['stop'] and reply['id_slot']==-1), (
                    q['id_slot'],reply.get('id_slot'),reply.get('stop'),
                    len(parts),sorted(reply))
                if reply.get('content'):
                    parts.append((ms(origin),reply['content']))
                if reply.get('stop'):
                    break
        assert parts
        text=''.join(chunk for _,chunk in parts)
        ready=ms(origin)
        first=parts[0][0]
        if q['id_slot']==0:
            parsed=api.parse('["'+text,api.BROWSER_TOOLS)
            # Replay only the server pieces through the actual streaming
            # grammar callback to establish the first unique operation.
            observed=[]
            class Replay:
                def ask(self,_,*args,**kw):
                    nonlocal first
                    for i,(stamp,piece) in enumerate(parts):
                        kw['on_token']((kw['prefix'] if not i else '')+piece)
                        if observed and len(observed)==1:
                            first=stamp
                            break
                    return kw['prefix']+text
            api.plan(Replay(),'synthetic',current=live,context=api.BROWSER,location='none',
                     progress=lambda ops:observed.append(ops))
            assert observed and observed[0][0]==parsed[0]
        else:
            assert text in ('A','B') and len(parts)==1
        return dict(first=first,ready=ready,signature=checksum((q,text)),
                    prompt=reply['timings']['prompt_n'],cached=reply['timings']['cache_n'])
    finally:
        conn.close()


MODES={'serial':((0,),(2,),(5,)), 'after':((0,),(2,5)), 'together':((0,2,5),)}


def run(e,pool,requests,mode):
    result={}
    origin=clock()
    for part in MODES[mode]:
        barrier=Barrier(len(part))
        jobs={n:pool.submit(read,e,requests[n],origin,barrier) for n in part}
        result.update({k:v.result() for k,v in jobs.items()})
    return dict(total=ms(origin),first=result[0]['first'],
                support=max(result[0]['first'],result[2]['ready'],result[5]['ready']),
                signature=checksum([result[k]['signature'] for k in sorted(result)]),data=result)


def reset(e,pool,workers,*,touched=None):
    # Only public strings. Explicitly address distinct slots with no disk storage.
    values={0:api.PRIME,2:api.ATTRIBUTION,**e._checks}
    if touched is not None:
        values={i:values[i] for i in touched}
    def clear(k):
        q=dict(prompt=e._head+values[k],n_predict=1,temperature=0,id_slot=k,cache_prompt=True)
        ans=e._post('POST','/completion',q,timeout=20)
        assert ans.get('stop') and not ans.get('truncated')
        assert ans['id_slot']==k
        return (ans.get('tokens_evaluated'),ans.get('tokens_predicted'))
    t=clock()
    stats=[]
    for j in range(0,len(values),workers):
        stats.extend(pool.map(clear,tuple(values)[j:j+workers]))
    return dict(ms=ms(t),workers=workers,stats=stats)


def serve(trial):
    samples=[collect(w) for w in REVISIONS]
    start=subprocess.Popen
    def launch(args,**kw):
        assert '--offline' in args and '--kv-unified' in args
        args[args.index('--threads-http')+1]='4'
        return start(args,**kw)
    out=LAB/f'dispatch-{int(clock()*1000)}.jsonl'
    print(out,flush=True)
    stats={}
    records=[]
    with owner(),patch.object(subprocess,'Popen',launch),BenchEngine('vulkan','e4') as e,\
            watch(e,stats),ThreadPoolExecutor(4) as pool,out.open('x') as stream:
        assert (e._head,e._tail)==('<|turn>user\n','<turn|>\n<|turn>model\n')
        assert len(e._checks)==12
        def emit(**kw):
            print(json.dumps(kw),file=stream,flush=True)
        for n in (1,4,4,1):
            # Displace every public prefix even before the first run.
            for slot in (0,2,*e._checks):
                reply=e._post('POST','/completion',dict(prompt='.',n_predict=1,temperature=0,
                                                        id_slot=slot,cache_prompt=False),timeout=20)
                assert reply.get('stop') and not reply.get('truncated')
            r=reset(e,pool,n)
            emit(initial=r)
            print('public',n,r['ms'],flush=True)
            if trial:
                break
        e.prime(api.PRIME)
        for i,bodies in enumerate(samples[:3] if trial else samples):
            reference=None
            order=list(MODES)
            for mode in order[i%3:]+order[:i%3]:
                row=run(e,pool,bodies,mode)
                reference=reference or row['signature']
                same=row['signature']==reference
                r=reset(e,pool,3 if i%2 else 1,touched=bodies)
                emit(i=i,mode=mode,match=same,result=row,reset=r)
                records.append((mode,row,same))
                print(i,mode,same,row['first'],row['support'],row['total'],r['ms'],flush=True)
        # Reestablish the baseline state before exit even on a mismatch.
        e._used.update(e._checks)
        e.forget()
    print(stats)
    assert stats['samples'] and not stats['unexpected']
    for mode in MODES:
        group=[r for m,r,_ in records if m==mode]
        print(mode,len(group),[round(median(r[k] for r in group),2) for k in ('first','support','total')])
    if not all(s for m,r,s in records):
        raise SystemExit(2)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    action,=sys.argv[1:]
    if action=='--check':
        print('inert bundles',len([collect(words) for words in REVISIONS]))
    elif action in ('--smoke','--live'):
        serve(action=='--smoke')
    else:
        raise ValueError('Specify --check, --smoke or --live')
