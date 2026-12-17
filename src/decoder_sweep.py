"""Offline decoder comparison on paired synthetic clips, without UI or actions."""
import hashlib
import time
from pathlib import Path
from statistics import median
from transfer_check import cases, audio
from negation_check import vetoes
from open_speech import Revision
from transfer_report import normalize
from stability_report import write
from agent import withdrawn
from reconcile import SMALL

def sweep():
    clips=[(group,i,lang,phrase,audio(lang,phrase))
           for group,items in [('command',cases),('veto',vetoes)]
           for i,(_,lang,phrase,_) in enumerate(items)]
    rows=[]
    for model,path,beams in [('base',None,(1,2,4)),('small',SMALL,(1,2))]:
        decoder=Revision(path)
        for beam in beams:
            decoder.decode(clips[0][-1],'en',beam=beam)
            subset=[]
            for group,i,lang,phrase,pcm in clips:
                start=time.perf_counter()
                text=decoder.decode(pcm,lang,beam=beam)
                elapsed=round((time.perf_counter()-start)*1000)
                subset.append(dict(model=model,beam=beam,group=group,id=i,lang=lang,
                                   sha=hashlib.sha256(pcm).hexdigest(),phrase=phrase,heard=text,
                                   exact=normalize(text)==normalize(phrase),veto=withdrawn(text),ms=elapsed))
            rows.extend(subset)
            print(model,beam,median(r['ms'] for r in subset),
                  sum(r['exact'] for r in subset if r['group']=='command'),
                  sum(r['veto'] for r in subset if r['group']=='veto'),
                  [(r['id'],r['heard']) for r in subset if r['group']=='command' and not r['exact']],flush=True)
        del decoder
    write(Path('.local/decoder-samples.csv'),rows)

if __name__=='__main__':
    sweep()
