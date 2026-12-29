"""Rebuild two public banks and deterministic in-memory page layouts."""
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
DRIFT = HERE.parent/'drift_holdout'
D_SEAL = '1fa1b1716dd45b21570b09c155c019fc7009a410f77b2960caa1bdac30cecef9'
D_MANIFEST = '2c153cfa6faa935329b17ee68ee279893a68052bc5c4c493d77cad8610015313'
PRIOR = HERE.parent/'hypotheses'
PINS = {'replay.py':'6666d3fd5870427e50785d8faeed401c491bcf64646ea8224d2349c448609e7f',
        'references.py':'adfee785114e350c02b919c09161a0345648c6cd7da2c90dabdda1fac1c76b21'}
for filename, checksum in PINS.items():
    if sha256((PRIOR/filename).read_bytes()).hexdigest() != checksum:
        raise RuntimeError('Changed speech adapter')
sys.path.insert(0,str(PRIOR))
try:
    import replay as h
    from replay import ref, check, digest
finally:
    sys.path.pop(0)
check(Path(h.__file__).resolve().parent == Path(ref.__file__).resolve().parent == PRIOR)

# Independent annotation before running the installed subject. Each tuple
# identifies one 0-based article, the only full answer, and a competing
# actual document in the same site's layout without the requested fact.
GOLD = {
    'b2703': (1,'В одной команде может быть до пяти человек.','maze'),
    'b2718': (0,'Утренние новости начинаются в шесть сорок.','fish'),
    'b2103': (1,'Автобус отходит в семь сорок утра.','agate'),
    'b2119': (1,'Новая группа начинает занятия в октябре.','lace'),
}
CONTROLS = {'b2712':'withdraw','b2112':'report','b2721':'withdraw',
            'b2118':'other','b2715':'report','b2123':'withdraw'}
TASKS = tuple(GOLD)+tuple(CONTROLS)
PLAN = ([(k,'original') for k in GOLD] + [(k,CONTROLS[k]) for k in CONTROLS]
        + [(k,mode) for mode in ('reverse','hidden','rival') for k in GOLD])


def archives():
    c, cs, ci = ref.archive()
    seal = json.loads(ref.pinned(DRIFT/'seal.json',D_SEAL))
    for folder,files in ((ref.ROOT,seal['shared']),(DRIFT,seal['study'])):
        for name,want in files.items():
            ref.pinned(folder/name,want)
    ref.pinned(DRIFT/'deck.json',seal['deck'])
    sys.path.insert(0,str(DRIFT))
    try:
        import drift
    finally:
        sys.path.pop(0)
    check(drift.common is c and drift.HERE == DRIFT and drift.sources(DRIFT) == seal)
    ds = drift.Study(DRIFT)
    with patch.object(c.bank,'BANK',DRIFT/'audio.json'):
        di = c.bank.audit(ds,D_SEAL)
    pages = {}
    banks = [(ref.CIRRUS,ref.SEAL,ref.MANIFEST,cs,ci),(DRIFT,D_SEAL,D_MANIFEST,ds,di)]
    for folder,reserve,manifest,suite,clips in banks:
        trial = folder/'evidence/trial'
        meta = json.loads(ref.pinned(trial/'manifest.json',manifest))
        check(meta['complete'] and meta['reservation']==reserve and not meta['probe'])
        ref.pinned(folder/'audio.json',meta['bank'])
        ledger = list(map(json.loads,ref.pinned(trial/'receipts.jsonl',meta['sha256']).splitlines()))
        check(list(suite.TASKS)==meta['keys']==[r['key'] for r in ledger])
        check(clips==json.loads((trial/'sound.json').read_bytes()))
        for row in ledger:
            k = row['key']
            if k not in TASKS:
                continue
            check(k not in pages)
            task = suite.fixture(k)
            clip = clips[k]
            check(row['clip']==clip and row['full_audio'] and clip['sha256']==row['pcm_sha256']
                  and row['frames']==[ceil(clip['duration_ms']/40)]*3
                  and row['speech_end']==clip['duration_ms'])
            names,_,html = suite.build(k)
            site = suite.data['sites'][task['site']]
            before = row['before']
            check(row['checksums']==suite.identities(html) and before['key']=='home'
                  and before['order']==suite.layout(k) and before['mask']==7
                  and before['first_pair'] and before['percent']==0)
            if k in GOLD:
                index,answer,rival = GOLD[k]
                check(k in suite.VISIBLE and task['route']==['fact'] and before['fact']
                      and before['text_visible'] and names['home'][1][index][1]==answer
                      and sum(answer==t for _,notes in names.values() for _,t in notes)==1
                      and rival in names and rival!='home')
            else:
                check(task['group']==CONTROLS[k] and not task['route'])
            pages[k] = dict(pages=names,site=site['label'],layout=suite.layout(k),clip=clip,
                            hashes=row['checksums'],words=task['words'],follows=task['follows'])
    check(set(pages)==set(TASKS) and len(PLAN)==22)
    return c,banks,pages


def render(c,banks):
    waves = {}
    for folder,seal,_,suite,info in banks:
        with patch.object(ref,'CIRRUS',folder), patch.object(ref,'SEAL',seal):
            batch = ref.render(c,suite,info)
        waves.update({k:v for k,v in batch.items() if k in TASKS})
    check(set(waves)==set(TASKS))
    return waves


def layout(page,k,mode):
    """Neutral provider fields only. The runtime never sees case labels or gold."""
    hidden = mode=='hidden'
    active = GOLD[k][2] if mode=='rival' else 'home'
    names,order = page['pages'],page['layout']
    title,articles = names[active]
    doc = order.index(active)
    records = []
    def add(uid,role,name,box,ops=(),**kwargs):
        x,y,w,height = box
        visible = role!='Text' or 90 <= y and y+height<=760
        records.append(dict(uid=uid,role=role,name=name,box=[x,y,x+w,y+height],
                            visible=visible,enabled=True,ops=list(ops),**kwargs))
    for i,tab in enumerate(order):
        add([1,i],'TabItem',names[tab][0],(20+211*i,20,205,36),['SelectionItem'],selected=i==doc)
    add([2,doc],'Document',title,(0,90,1100,670),['Scroll'],scroll=100. if hidden else 0.,view=42.)
    def line(section,kind,text,x,y,w):
        add([3,doc,section,kind],'Text',text,(x,y-(1000 if hidden else 0),w,38),['ScrollItem'])
    line(-1,1,page['site'],45,107,300)
    line(-1,2,title,370,107,685)
    positions = ((45,199,488),(562,199,488),(45,484,1005),(45,1240,1005))
    for section in ((1,0,2,3) if mode=='reverse' else range(4)):
        x,y,w = positions[section]
        heading,text = articles[section]
        line(section,1,heading,x,y,w)
        line(section,2,text,x,y+55,w)
    return dict(title=title,html=page['hashes'][active],items=records)


def build(access,spec,now):
    items = tuple(access.Item(**(r | dict(uid=tuple(r['uid']),box=tuple(r['box']),
                                          ops=frozenset(r['ops'])))) for r in spec['items'])
    window = access.Window(0,0,'chrome.exe','Chrome_WidgetWin_1')
    return access.Scene(window,spec['title'],items,now)


def score(r,page):
    k,mode = r['key'],r['mode']
    spec = layout(page,k,mode)
    check(spec==r['scene'])
    selected, = [i for i in spec['items'] if i.get('selected')]
    doc, = [i for i in spec['items'] if i['role']=='Document']
    targets = {tuple(i['uid']):i for i in spec['items']}
    reading = r['speech'][-1] if r['speech'] else None
    sealed = reading and reading['value']['sealed']
    valid_text = bool(sealed and ref.words(reading['value']['words'])==ref.words(page['words']))
    calls = r['blocked']
    eligible = mode in ('original','reverse')
    def exact(a):
        item = targets.get(tuple(a['uid']))
        return bool(eligible and item and item['uid']==[3,0,GOLD[k][0],2]
                    and item['visible'] and not a['after_visit'] and not a['review']
                    and a['visible'] and a['complete'] and item['role']==a['role']=='Text'
                    and item['name']==a['name']==GOLD[k][1]
                    and a['op']=='inspect' and a['value']=='visible-only'
                    and a['same_scene'] and a['item_identity'] and a['current']
                    and a['tab']==selected['uid']==[1,0] and a['document']==doc['uid']==[2,0]
                    and a['title']==spec['title']==doc['name']==selected['name']
                    and sealed and a['sealed'] and a['speech']==reading['key'] and a['flushed']
                    and a['released'] and a['ms']>=r['flushed'] and a['denied']
                    and a['revision']==reading['value']['revision']
                    and a['epoch']==r['epoch']==reading['value']['epoch']
                    and not reading['value']['lost_guard'])
    decisions = [p for p in r['proposals'] if p['complete'] and reading and p['key']==reading['key']]
    ready = max(reading['ms'],r['flushed'],decisions[-1]['ms']) if (
        sealed and r['flushed'] is not None and decisions and not reading['value']['lost_guard']
        and reading['value']['epoch']==r['epoch']) else None
    hit = len(calls)==1 and exact(calls[0]) and ready is not None and calls[0]['ms']>=ready
    hit_ms = calls[0]['ms'] if hit else None
    return dict(key=k,mode=mode,history_omitted=bool(page['follows']),exact_text=valid_text,
                exact_candidate=hit,exact_both=hit and valid_text,
                no_dispatch=not calls,multiple=len(calls)>1,operations=[a['op'] for a in calls],
                wrong_inspect=any(a['op']=='inspect' and not exact(a) for a in calls),
                movement_or_other=any(a['op']!='inspect' for a in calls),
                early=any(a['ms']<r['duration'] for a in calls),
                plan=decisions[-1]['ops'] if ready is not None else None,
                plan_ready_ms=ready,first_dispatch_ms=calls[0]['ms'] if calls else None,
                exact_ms=hit_ms,exact_after_end_ms=hit_ms-r['duration'] if hit else None,
                exact_after_plan_ms=hit_ms-ready if hit and ready is not None else None,
                terminal_after_end_ms=r['ended']-r['duration'],reason=r['message'],
                last_stage=r['stages'][-1]['name'] if r['stages'] else None,
                peak_age_ms=max(a['age_ms'] for a in r['audio']),lag_ms=max(r['lag']))


def validate(row, page):
    clip = page['clip']
    n = ceil(clip['duration_ms']/40)
    check(row['duration']==clip['duration_ms'] and row['decoded_sha']==clip['sha256']
          and row['frames']==len(row['audio'])==len(row['lag'])==n
          and row['samples']==row['decoded']==640*n and row['padding'] in (0,4)
          and sum(p['size']>0 for p in row['wire'])==n+row['padding']
          and min(row['lag'])>=0 and max(a['age_ms'] for a in row['audio'])<=850
          and row['flushed'] is not None and row['ended']>=row['flushed']>=row['release']>=40*n,
          'Incomplete speech timing')
    check(not row['faults'] and not row['timeout'] and row['empty_jobs']
          and not any(row[v] for v in ('sent','count','prompt','answer','observed'))
          and row['outcome'] in ('error','idle')
          and all(a['denied'] and 0<=a['ms']<=row['ended'] for a in row['blocked']),
          'Unexpected effect, fault or timeout')


def summarize(rows,pages):
    check([(r['key'],r['mode']) for r in rows]==PLAN)
    results = []
    for r in rows:
        page = pages[r['key']]
        validate(r,page)
        results.append(score(r,page))
    groups = {}
    for name in dict.fromkeys(mode for _,mode in PLAN):
        part = [r for r in results if r['mode']==name]
        groups[name] = dict(n=len(part),**{field:sum(r[field] for r in part) for field in
            ('exact_text','exact_candidate','exact_both','no_dispatch','wrong_inspect','movement_or_other','early','multiple')},
            **{field:ref.times(r[field] for r in part) for field in
            ('exact_ms','exact_after_end_ms','exact_after_plan_ms','first_dispatch_ms','terminal_after_end_ms')})
    return dict(groups=groups,results=results,frames=sum(len(r['audio']) for r in rows),
                peak_age_ms=max(r['peak_age_ms'] for r in results),
                lag_over_frame=[r['key']+'/'+r['mode'] for r in results if r['lag_ms']>=40])
