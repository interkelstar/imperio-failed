"""Replay disclosure-only chains on CPU with two and fifteen contexts."""
from pathlib import Path
import json
import subprocess
import sys
from time import perf_counter as clock
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from slot_pool import api, checksum, tasks, trial, ms, psutil, LAB, emit
from dispatch_batch import owner
from desk_engine import Engine


class Processor(Engine):
    def __init__(self,mode):
        self.trace=[]
        self.pending=set()
        self.mode=mode
        self.cold=True
        if mode in ('base','runtime'):
            super().__init__('cpu',policy_cache=mode=='runtime')
            return
        assert mode in ('pool','lazy')
        # Borrow the current policy routing without enabling offload.
        spawn=subprocess.Popen
        def launch(args,**kw):
            assert Path(args[0]).name=='llama-app.exe' and args[1]=='serve' and '--offline' in args
            assert args[args.index('--parallel')+1]=='15'
            assert args[-5:]==['--device','Vulkan0','--gpu-layers','all','--swa-full']
            return spawn(args[:-5]+['--device','none','--gpu-layers','0',
                                     '--no-op-offload','--swa-full'],**kw)
        with patch.object(subprocess,'Popen',launch):
            super().__init__('vulkan')
        self.backend='cpu'

    def _restore(self,prefix):
        if self.cold and self.mode=='lazy':
            # Only during initial startup, before any private prompt.
            assert not self._public and not self._screen and self._used==set(self._checks)
            answer=self._post('POST','/completion',dict(prompt=self._head+prefix,n_predict=1,
                              temperature=0,id_slot=0,cache_prompt=True),timeout=20)
            assert answer['stop'] and not answer['truncated']
        else:
            super()._restore(prefix)
        self.cold=False

    def _request(self,conn,method,path,body):
        if path=='/completion' and body.get('stream'):
            self.trace.append(dict(digest=checksum(dict(body,id_slot=self.logical)),
                                   physical=body['id_slot']))
        return super()._request(conn,method,path,body)

    def ask(self,prompt,*args,**kw):
        self.logical=kw.get('slot',0)
        answer=super().ask(prompt,*args,**kw)
        self.trace[-1].update(answer=checksum(answer),ms=self.ms,ttft=self.ttft_ms,**self.usage)
        return answer


def main(args):
    selection,*modes=args
    assert selection in ('short','full') and modes
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    path=LAB/f'processor-{int(clock()*1000)}.jsonl'
    print(path,flush=True)
    reference={}
    previous=(LAB/'pool-799523885.jsonl').read_bytes()
    from hashlib import sha256
    assert sha256(previous).hexdigest()=='bb8c6434e99d3426c0043a408e07a8f5731d245c01e8cbdfd97d67ea95373d14'
    controls={r['i']:r for r in map(json.loads,previous.splitlines()) if r['index']==0 and 'i' in r}
    with owner(), path.open('x') as out:
        for index,mode in enumerate(modes):
            t=clock()
            with Processor(mode) as e:
                started=ms(t)
                t=clock()
                e.prime(api.PRIME)
                prime=ms(t)
                proc=psutil.Process(e.proc.pid)
                assert '--no-op-offload' in proc.cmdline()
                slots=[s['n_ctx'] for s in e._post('GET','/slots')]
                assert len(slots) in (2,15) and min(slots)>=4096
                emit(out,arm=mode,index=index,load=started,prime=prime,slots=slots)
                print(index,mode,'ready',started,prime,len(slots),flush=True)
                for i,(tag,data) in enumerate(tasks()):
                    row=trial(e,tag,data)
                    assert [r['digest'] for r in row['calls']]==[r['digest'] for r in controls[i]['calls']]
                    changed=[j for j,(a,b) in enumerate(zip(row['calls'],controls[i]['calls'],strict=True))
                             if a['answer']!=b['answer']]
                    same=reference.setdefault(i,row['signature'])==row['signature']
                    mem=proc.memory_info()
                    assert all(not c.raddr or c.raddr.ip=='127.0.0.1' for c in proc.net_connections('inet'))
                    emit(out,arm=mode,index=index,i=i,same=same,changed=changed,
                         private=mem.private>>20,rss=mem.peak_wset>>20,**row)
                    print(index,i,mode,same,changed,tag,row['active'],row['reset'],
                          [r['cache_n'] for r in row['calls']],mem.private>>20,flush=True)
                    if selection=='short' and i==3:
                        break
            assert e.proc.poll() is not None


if __name__=='__main__':
    main(sys.argv[1:])
