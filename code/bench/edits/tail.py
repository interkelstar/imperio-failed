"""Retrospective ablation. Expose a verified prefix as context only."""
from dataclasses import replace
import json
from pathlib import Path
import sys
from time import perf_counter as clock
import argparse

sys.path.insert(0,str(Path(__file__).parent))
from held import ROWS
from study import Engine, PRIME, Ledger, alternative, summarize


class ChangeOnly(Ledger):
    def project(self,engine,words,current):
        offset = len(self.heard)+1 if words.startswith(self.heard+' ') else 0
        # A previous effect remains in the history. Once the transcript
        # changed, only words on the new side can propose a new effect.
        result = super().project(engine,words[offset:],current)
        return tuple(replace(x,start=x.start+offset,end=x.end+offset) for x in result)


def run(original):
    import study
    prior=[json.loads(line) for line in original.read_text('utf-8-sig').splitlines() if line.startswith('{')]
    assert len(prior)==len(ROWS)==48
    study.Ledger=ChangeOnly
    with Engine() as engine:
        engine.prime(PRIME)
        for i,(tag,heard,words,labels,visited,wanted,fact) in enumerate(ROWS):
            r=prior[i]
            assert r['i']==i and r['kind']==tag
            assert r['expected']==([] if visited==wanted else ['tab'+str(wanted)])+(['read'+str(wanted)] if fact else [])
            engine.forget()
            t0=clock()
            r['edit'],r['edits']=alternative(engine,heard,words,labels,visited)
            r['edit_ms']=round((clock()-t0)*1000)
            r['agreement']=r['edit'] if r['edit']==r['base'] else []
            print(json.dumps(r,ensure_ascii=False),flush=True)
    summarize(prior)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    parser=argparse.ArgumentParser()
    parser.add_argument('journal',type=Path)
    run(parser.parse_args().journal)
