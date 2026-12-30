"""Memory-only stream doubles for the exact HTTP and retirement instrumentation."""
from copy import deepcopy
import json
from time import perf_counter_ns as tick
from types import SimpleNamespace
from unittest.mock import patch

from measure import profile


def simulated(t,api,restore):
    class Loop:
        status = 200
        sock = None

        def request(self,method,path,body,headers):
            t.LOCAL.row['ns']['sent'] = tick()
            if path=='/slots':
                self.data = [dict(n_ctx=4096)]*15
            elif path=='/health':
                self.data = dict(status='ok')
            elif path=='/tokenize':
                self.data = dict(tokens=[1]*60)
            else:
                assert path=='/completion'
                payload = json.loads(body)
                self.data = dict(id_slot=payload['id_slot'],stop=True,content='',
                                 timings=dict(cache_n=0,prompt_n=60,predicted_n=1,prompt_ms=1))
                event = dict(id_slot=-1,stop=False,content='A')
                self.lines = iter(b'data: '+json.dumps(x).encode()+b'\n' for x in (event,self.data))
                if getattr(t.LOCAL,'gate',None):
                    t.LOCAL.gate.trigger('sent')

        def getresponse(self):
            return self

        def read(self):
            return json.dumps(self.data).encode()

        def readline(self,size):
            return next(self.lines)

        def __enter__(self):
            return self

        def __exit__(self,*exc):
            pass

        def close(self):
            pass

    class Simulated(profile(t,api,restore)):
        def _launch(self,*args):
            self.proc = SimpleNamespace(poll=lambda: None)
            self._head,self._tail = '<|turn>user\n','<turn|>\n<|turn>model\n'
            self._checks = self._check_prefixes()
            self._used = set(self._checks)
            self._static = None
            self._reserve_public()
            self._pristine = True

        def _connect(self,timeout):
            return Loop()

        def _reap(self):
            self.proc = None
    return Simulated


def blank(arm):
    return dict(arm=arm,rows=[],cases=[],memory=dict(timeline=[dict(peak_commit=1,available=2,headroom=3)]))


def boundaries(t,api,test):
    full = [0,2,*range(3,15)]
    for mode in ('cancel','dirty','scratch','uncertain','other','replaced','failed','spill','cpu'):
        with test(blank('B')) as e:
            start = len(e.record['rows'])
            if mode=='cancel':
                e.cancel()
            elif mode=='dirty':
                e.ask('synthetic')
                start += 1
            elif mode=='scratch':
                assert e.prepare('fixture')
                start += 1
            elif mode=='uncertain':
                e._uncertain = True
            elif mode=='replaced':
                e._baseline = object()
            elif mode=='cpu':
                e.backend = 'cpu'
            if mode=='other':
                def public(method,path,body,timeout):
                    slot = body['id_slot']
                    assert body['prompt']==(e._head+'other' if slot==0 else '.')
                    e.record['rows'].append(dict(slot=slot))
                    return dict(stop=True)
                with patch.object(e,'_post',public):
                    e.prime('other')
            else:
                e.prime(api.PRIME)
            slots = [r['slot'] for r in e.record['rows'][start:]]
            if mode in ('scratch','uncertain','replaced'):
                assert slots==[1,*full]
            elif mode=='cpu':
                assert slots==[0]
            elif mode in ('failed','spill'):
                assert slots==[0,2,5]
                if mode=='failed':
                    assert e.ask(api.SCROLL_SOURCE+'synthetic',slot=4)
                    with patch.object(e,'_post',return_value=dict(stop=True,truncated=True)):
                        try:
                            e.forget()
                            raise AssertionError('Failed retirement accepted')
                        except RuntimeError as err:
                            assert str(err)=='Slot did not clear'
                    assert e._closed.is_set() and e.proc is None and 4 in e._used
                else:
                    e._reserved = {k:470 for k in e._static}
                    before = e._reserved.copy()
                    e.ask(api.AFTER_VISIT+'x'*700,slot=3)
                    assert e.active['slot']==1 and e._screen and not e._used
                    assert e._reserved==before
                    e.forget()
                    assert e.record['rows'][-1]['slot']==1 and e._reserved==e._static
            else:
                assert slots==full


def checks(t,api,tasks,refs,change,exercise,report):
    pair = []
    with patch.object(t.engine,'SimpleQueue',t.Mailbox):
        for arm,restore in [('A',t.engine.Engine._restore),('B',change)]:
            test = simulated(t,api,restore)
            rec = blank(arm)
            with test(rec) as e:
                exercise(e,SimpleNamespace(),api,tasks,refs,tick(),False)
                assert len([r for r in rec['rows'] if r['phase']=='launch'])==13
            rec['complete'] = True
            pair.append(rec)
        boundaries(t,api,test)
    sample = pair+deepcopy(pair[::-1])
    assert report(sample)['parity']
    assert not report(sample)['legacy_match']  # A dummy reply is not a real historic response.
    sample[-1]['cases'][0]['signatures'][2] = 'wrong'
    assert not report(sample)['parity']
    print('Inert streams, 50 pinned logical bodies, two cancellations, parity and erasure checks passed.')
