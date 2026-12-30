"""Cross the two obligation estimates without attributing any authority to them."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import capture
sys.path.insert(0,str(capture.HERE.parent/'revision'))
from startup_trace import exclusive,descendants_clear,memory
from desk_resident import Engine, PRIME
from desk_intent import visit_question,visit_goal,requests_evidence
from desk_session import freeze, presentation
from desk_speaker import normalized
import ort


def run(pin,name,digest,model):
    assert name==Path(name).name and name.startswith('owed-')
    ledger = (capture.ROOT/'.local'/name).read_bytes()
    assert sha256(ledger).hexdigest()==digest
    data = [json.loads(v) for v in ledger.splitlines()]
    stats = {k:Counter() for k in capture.KINDS}
    def active():
        return True
    with exclusive():
        m = memory()
        assert m['available']>9200 and m['headroom']>8500,m
        predict = ort.load(model)
        costs = []
        with Engine(backend='vulkan') as engine:
            engine.prime(PRIME)
            for row, (idx,_,kind,rate) in zip(data,capture.jobs(pin),strict=True):
                assert (row['index'],row['pin'],row['rate']) == (idx,pin,rate)
                if row['blocked'] or not row['ready']:
                    continue
                words = [w for w in (row['text'],row['other']) if w]
                assert words and min(memory()[k] for k in ('available','headroom'))>480
                roles = [predict(normalized(w))[2] for w in words]
                pending = [max(range(5),key=v.__getitem__)>=3 for v in roles]
                start = time.perf_counter()
                old = [visit_question(engine,w,active) for w in words]
                elapsed = (time.perf_counter()-start)*1000
                costs.append(elapsed)
                clear = not any(freeze(w) or presentation(w) for w in words)
                answer = ((any(old) or any(pending)) and clear and
                          all(visit_goal(engine,w,active)=='answer' for w in words))
                recover = (not any(old) and all(pending) and answer
                           and all(requests_evidence(engine,w,active) for w in words))
                tally = stats[kind]
                tally.update(n=1,old=int(any(old)),joint=int(any(old+pending)),
                             alert=int(not any(old) and any(pending)),
                             original_lookup=int(all(old) and answer),possible_inspect=int(recover))
                print(idx,old,pending,clear,answer,recover,round(elapsed,2),flush=True)
                engine.forget()
        assert descendants_clear()
    import numpy as np
    print({k:dict(v) for k,v in stats.items()})
    print('original_ms',len(costs),np.percentile(costs,[50,95,100]))


if __name__ == '__main__':
    if not __debug__ or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError('Use private interpreter with -I -B')
    run(*sys.argv[1:])
