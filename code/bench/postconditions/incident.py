"""Diagnostic only after freezing both designs. Never a training fixture."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).parent))
from where import measure, Case, Encoder, Retrieval
from measure import infer, Engine, PRIME


def run():
    archive = Path(__file__).parents[1]/'orbit_holdout'
    sys.path.insert(0,str(archive))
    from briefs import PAGES
    log, = (archive/'evidence').glob('trial-*.jsonl')
    trials = [json.loads(row) for row in log.read_bytes().splitlines()]
    def final(number):
        row, = [r for r in trials if r['case']['key']==number]
        utterance, = [v[0] for _,k,v in row['events'] if k=='speech' and v[1]]
        strip = tuple(PAGES[k][0] for k in row['before']['order'])
        return utterance,strip
    words,titles = final('b177')
    # The observer did not record every native UIA title suffix. Also test
    # position annotations from synthetic page captions at two dimensions.
    cases = [Case('base','plain',words,titles,0,'VETO')]
    for height in (3440,4661):
        captions = tuple(t+' · 0/'+str(height+i*101)+' · 0' for i,t in enumerate(titles))
        cases.append(Case(str(height),'dynamic',words,captions,0,'VETO'))
    mini,e5=Encoder(),Retrieval()
    with Engine() as engine:
        engine.prime(PRIME)
        measure(cases,engine,mini,e5)
        words,_ = final('b184')
        print('b184',[(label,infer(engine,label,words)) for label in ('plan',0,1)])


if __name__ == '__main__':
    run()
