"""Observe authenticated requests and verify the physical KV ledger."""
from contextlib import contextmanager
from hashlib import sha256
import json
from time import perf_counter_ns as tick
from types import SimpleNamespace

from study import digest


def ms(start, end=None):
    return round(((tick() if end is None else end)-start)/1e6, 3)


def routed(e, body):
    """Reconstruct the reservation from the previous high water, independent of _route."""
    wanted = e.logical
    before = e.before.copy()
    if wanted in (1,2) and body['n_predict']:
        hits = [n for n,p in e._checks.items() if n >= 5 and body['prompt'].startswith(e._head+p)]
        if hits:
            wanted, = hits
    actual = wanted
    if wanted >= 2:
        charge = min(4096, len(body['prompt'].encode())+body['n_predict']+32)
        if sum(before.values())-before[wanted]+charge > 6144:
            actual = 1
        else:
            before[wanted] = max(before[wanted], charge)
    assert before == e._reserved and sum(before.values()) <= 6144
    assert actual == body['id_slot']
    if actual == 1:
        assert e._screen
    elif actual in (0,2):
        assert actual in e._changed
    else:
        assert actual in e._used
    return wanted


def profile(t, api, restore):
    class Measured(t.Profile):
        _restore = restore

        def prepare(self, prompt):
            self.logical, self.before = 1, self._reserved.copy()
            self.active = t.LOCAL.caller = self.row('stream')
            try:
                return super().prepare(prompt, lambda: True)
            finally:
                del t.LOCAL.caller

        def ask(self, prompt, *args, **kw):
            self.logical, self.before = kw.get('slot',0), self._reserved.copy()
            reply = super().ask(prompt,*args,**kw)
            self.active['legacy_answer'] = digest(reply)
            return reply

        def _post(self, method, path, body=None, timeout=5):
            result = super()._post(method,path,body,timeout)
            if path == '/completion':
                slot = body['id_slot']
                assert result['id_slot']==slot and result['stop'] and not result.get('truncated')
                if slot >= 2:
                    times = result['timings']
                    assert times['cache_n']+times['prompt_n']+1 <= self._static[slot]
            return result

        def _request(self, conn, method, path, body):
            if path == '/tokenize':
                assert body['content'] in {self._head+i for i in (api.ATTRIBUTION,*self._checks.values())}
            if path != '/completion':
                return super()._request(conn,method,path,body)
            row, slot = t.LOCAL.row, body['id_slot']
            row['body'] = digest(body)
            if not body.get('stream'):
                instruction = {0:api.PRIME,1:'',2:api.ATTRIBUTION,**self._checks}[slot]
                assert body == dict(prompt=self._head+instruction if instruction else '.',
                                    n_predict=1,temperature=0,id_slot=slot,cache_prompt=bool(instruction))
                return super()._request(conn,method,path,body)
            row.update(target=routed(self,body),logical=self.logical,reserve=self._reserved.copy(),
                       legacy_request=digest(dict(body,id_slot=self.logical)))
            response = super()._request(conn,method,path,body)

            @contextmanager
            def watched():
                with response as stream:
                    text = sha256()
                    def read(size):
                        data = stream.readline(size)
                        if data.startswith(b'data:'):
                            frame = json.loads(data[5:])
                            assert (frame['id_slot']==slot or not frame['stop'] and frame['id_slot']==-1)
                            assert not frame.get('error') and not frame.get('truncated')
                            text.update(frame.get('content','').encode())
                            if frame['stop']:
                                row.update(terminal=frame['id_slot'],raw=text.hexdigest())
                        return data
                    yield SimpleNamespace(readline=read)
            return watched()

    return Measured


class Cancel:
    """Run on the actual send return or first content before mailbox handoff."""
    start = end = None

    def __init__(self,e,stage):
        self.engine,self.stage = e,stage

    def trigger(self,stage):
        if stage == self.stage and self.start is None:
            self.start = tick()
            self.engine.cancel()
            self.end = tick()


def reset(e, api, start, *, initial=False):
    rows = e.record['rows']
    at = len(rows)
    public = [0,2,*range(3,15)]
    if initial:
        assert e._pristine and e._used==set(e._checks) and not e._public
        assert set(e._static)==set(range(2,15)) and sum(e._static.values()) <= 6144
        expected = public if e.record['arm']=='A' else [0,2,5]
    else:
        assert not e._uncertain and all(r['kind']=='stream' for r in rows[start:at])
        touched = {r['slot'] for r in rows[start:at]}
        expected = [n for n in (1,*public) if n in touched] if touched else [0,2]
    e.phase = 'prime' if initial else 'reset'
    begin = tick()
    if initial:
        e.prime(api.PRIME)
    else:
        e.forget()
    ended = tick()
    writes = rows[at:]
    assert [r['slot'] for r in writes]==expected and all(r['ok'] for r in writes)
    assert not (e._changed or e._screen or e._used or e._uncertain or e._pristine)
    assert e._baseline is e.proc and e._reserved==e._static and not e._demand
    assert e._socket is None and not (e._reader and e._reader.is_alive())
    assert e.proc.poll() is None
    if not initial:
        assert all(r['ns']['drained'] <= writes[0]['ns']['start'] for r in rows[start:at])
    return dict(slots=expected,bodies=[r['body'] for r in writes],ms=ms(begin,ended))


def episode(e, api, recipe, reference=None):
    rows = e.record['rows']
    start = len(rows)
    e.group, e.phase = recipe['key'], 'prepare'
    begin = tick()
    if 'prepare' in recipe:
        assert e.prepare(recipe['prepare'])
        assert e.active['terminal']==1
    active = tick()
    cancel = recipe.get('cancel')
    if cancel:
        assert len(recipe['calls'])==1
        assert cancel!='sent' or not any(r.get('slot')==4 for r in rows if r['kind']=='stream')
        gate = e.gate = Cancel(e,cancel)
        epoch = e._epoch
    for i,(name,prompt,limit,kw) in enumerate(recipe['calls']):
        e.phase = name
        try:
            e.ask(prompt,limit,current=lambda: True,**kw)
            assert not cancel, 'Cancelled decision escaped'
        except InterruptedError:
            assert cancel and e.active['interrupted'] and 'answer' not in e.active
        finally:
            e.gate = None
        row = e.active
        if cancel:
            assert gate.start is not None and gate.end is not None and e._epoch == epoch+1
            assert row['slot']==4 and row['ns']['sent'] <= gate.start <= row['ns']['end']
            assert ('first' in row['ns']) == (cancel=='first')
        else:
            assert row['terminal']==row['slot'] and row['answer'] and row['raw']
            assert {'prompt_n','cache_n','predicted_n','prompt_ms'} <= row['usage'].keys()
            if reference is not None:
                assert row['legacy_request']==reference[i][0], (e.group,name,'request')
    end = tick()
    sent = rows[start:]
    assert len(sent)==len(recipe['calls'])+int('prepare' in recipe)
    clear = reset(e,api,start)
    if cancel:
        assert clear['slots']==[4] and gate.end <= tick()
    for a,b in zip(sent,sent[1:]):
        assert a['ns']['drained']<=b['ns']['reader']
    changed = [] if reference is None else [
        i for i,(row,ref) in enumerate(zip(sent,reference,strict=True)) if row['legacy_answer']!=ref[1]]
    calls = []
    for row in sent:
        item = {k:row.get(k) for k in ('phase','body','logical','target','slot','reserve','interrupted')}
        if not cancel:
            item.update(terminal=row['terminal'],raw=row['raw'],answer=row.get('answer'))
        calls.append(item)
    token = next((r['ns'].get('got_first') for r in sent if 'answer' in r),None)
    result = dict(key=e.group, active=ms(active,end), before_reset=ms(begin,end),
                  first=ms(begin,token) if token is not None else None,
                  reset=clear['ms'],cycle=ms(begin,end)+clear['ms'], legacy_drift=changed,
                  reset_slots=clear['slots'],reset_hash=digest(clear['bodies']),
                  signatures=[digest(r) for r in calls],slots=[r['slot'] for r in sent],
                  spills=[r['phase'] for r in sent if r['target']!=r['slot']],
                  prompted=sum(r.get('usage',{}).get('prompt_n',0) for r in sent),
                  cached=sum(r.get('usage',{}).get('cache_n',0) for r in sent))
    if cancel:
        result.update(cancel=cancel,cancel_ms=ms(gate.start,gate.end),
                      return_ms=ms(gate.start,row['ns']['end']),drain_ms=ms(gate.start,row['ns']['drained']))
    return result
