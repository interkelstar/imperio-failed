"""Fixed PCM and real single-document changes. No microphone or native key injection."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent),str(ROOT/'bench/revision')]
from moves import ROWS
from visit_setup import trial as test, prepared
del sys.path[:2]

PRIOR = ROOT/'bench/ring_holdout/evidence/trial-1798466648459241000.jsonl'
assert sha256(PRIOR.read_bytes()).hexdigest()=='ff31e97217b1cfd88c77cc2228000a91dcdf9770fad960ad5fe48dd37976af7e'
prior, = [r for line in PRIOR.read_bytes().splitlines() if (r:=json.loads(line))['case']['key']=='b277']
# Fixed, systematic sample. No exclusion based on proposals or outcomes.
SUBSET = ROWS[::3]
test.CASES = tuple((0,goal,(.96,1.08,1.02,1.0)[i%4],0,words)
                   for i,(_,words,goal) in enumerate(SUBSET))
test.CASES += ((0,('bottom',),1.,0,prior['case']['phrase'][0]),)
test.HERE = HERE
generate = test.generate
article = test.article


def observable(rows):
    # A browser can change its toolbar height without a scroll. Keep
    # the fixture caption current before freezing the catalog. Any
    # later geometry change is still fatal to the independent check.
    return article(rows)+"""<script>
        addEventListener("resize", () => { if (typeof log==="function") log() })
        addEventListener("visibilitychange", () => { if (!document.hidden) log() })
        </script>"""


def create(folder):
    # The final case uses the byte-identical clip from the earlier study.
    fixed = test.CASES
    try:
        test.CASES = fixed[:-1]
        generate(folder)
    finally:
        test.CASES = fixed
    source = ROOT/'bench/ring_holdout/sound.py'
    raw = subprocess.check_output([sys.executable,'-I','-B','-X','utf8',source,'--render'],timeout=90)
    clip = b64decode(json.loads(raw)['b277'][0],validate=True)
    assert sha256(clip).hexdigest()==prior['pcm_sha256']
    with (folder/str(len(fixed)-1)).open('xb') as f:
        f.write(clip)


def judge(host, ids, trace, attempts, events, s, target, goal):
    try:
        final, _, tabs = test.evidence(host, ids)
    except RuntimeError:
        print(json.dumps(dict(catalog=list(ids.values()), positions=trace)),flush=True)
        raise
    others = [(k,v) for k,v in tabs.items() if v[0]!=target]
    reasons = []
    if (any(ids[k]!=v for k,v in others) or final!=trace[-1][1]
            or any(t[0]!=target for _,t in trace)):
        reasons.append('document')
    if ([a for _,a,_ in attempts]!=list(goal) or any(t!=target for _,_,t in attempts)
            or [a for _,k,a in events if k=='sent']!=list(goal) or s.sent!=len(goal)):
        reasons.append('dispatch')
    observations=[v for _,k,v in events if k=='observed']
    if (len(observations)!=len(goal) or not all(ok for _,ok,_ in observations)
            or (s.outcome!='done' if goal else s.outcome not in ('idle','error') or s.answer)):
        reasons.append('outcome')
    limit = final[2]
    expected=[test.START]
    for op in goal:
        dest=(0 if op=='top' else limit if op=='bottom' else
              round(expected[-1]+(test.HEIGHT-limit)*test.FRACTION[op]))
        expected.append(max(0,min(limit,dest)))
    actual=[p[1] for _,p in trace]
    if len(actual)!=len(expected) or any(abs(u-v)>2 for u,v in zip(expected,actual)):
        reasons.append('trajectory')
    return reasons,expected


if __name__=='__main__':
    test.catalog, test.judge, test.generate, test.article = prepared, judge, create, observable
    raise SystemExit(test.main())
