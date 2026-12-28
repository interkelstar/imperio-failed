"""Only re-synthesized speech. Exercise the private worker and publication path."""
from collections import Counter
from pathlib import Path
from statistics import median
import sys
from threading import Event
from time import perf_counter

sys.path.insert(0,str(Path(__file__).parent))
from ambiguity import data
from next_giga import Worker, FINAL_CONTEXT_BYTES
from desk_session import Session, automatic_text, freeze


def exercise():
    clips = list(data())
    worker = Worker(desktop=True)
    stats, times = Counter(), []
    try:
        for group, key, negative, pcm, chunks in clips:
            session = Session(None,worker,None)
            with worker.decoding(Event()) as fresh:
                decoder = fresh()
                for start in range(0,len(pcm),1280):
                    partial = decoder.feed(pcm[start:start+1280])
                    assert decoder.refinement is None
                    if partial:
                        session._publish(partial,False,0)
                guard = freeze(session.speech.words)
                t = perf_counter()
                final = decoder.finish_window()
                times.append(1000*(perf_counter()-t))
                other = decoder.refinement
                assert (other is not None)==(len(pcm)<=FINAL_CONTEXT_BYTES)
                session._publish(final,True,0,refinement=other,padding=decoder.padding_text)
                state = session.speech
                assert state.sealed and worker.owner is None
                if guard and not freeze(automatic_text(final)):
                    assert state.lost_guard
                if other and freeze(automatic_text(other)) and not freeze(automatic_text(final)):
                    assert state.lost_guard
                stats[group,negative,'clips'] += 1
                for flag in ('revised','lost_guard'):
                    if getattr(state,flag):
                        stats[group,negative,flag] += 1
                if state.lost_guard:
                    print('withheld',group,key,negative,final,other,flush=True)
                session.discard()
                assert not session.speech.words
    finally:
        worker.close()
    print('clips',len(clips),'final median ms',round(median(times),2),'maximum',round(max(times),2))
    print(stats)


if __name__ == '__main__':
    exercise()
