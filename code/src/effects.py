"""Explicit operations over accessible providers. No key injection, paths or URL dispatch."""
import re
import time
from dataclasses import dataclass
from perception import get_pattern
from agent import withdrawn

def words(value):
    return ' '.join(re.findall(r'\w+',value.casefold().replace('ё','е')))

SCROLL={'scroll down':1,'scroll up':-1,'прокрути вниз':1,'прокрути вверх':-1,
        'листай вниз':1,'листай вверх':-1,'пролистай вниз':1,'пролистай вверх':-1}
SELECT=r'(?:select|выдели|выбери) (.+)'
TAB=r'(?:switch to (?:the )?(?:tab )?(.+?) tab|switch to (?:the )?tab (.+)|перейди на вкладку (.+))'
WRITE=r'(?:type (.+?) (?:into|in) (?:the )?(.+?)(?: field)?|введи (.+?) в поле (.+))'

def single(items):
    items=list(items)
    return items[0] if len(items)==1 else None

def ancestors(row,rows):
    index={r['id']:r for r in rows}
    while row.get('parent') in index:
        row=index[row['parent']]
        yield row

def in_document(row,rows):
    return any(p['role']=='Document' for p in ancestors(row,rows))

def named(rows,role,name):
    return single(r for r in rows if r['role']==role and words(r['name'])==name and len(r['name'])<100)

@dataclass(frozen=True)
class Effect:
    kind:str
    row:dict
    value:str=''
    review:bool=False

    @property
    def label(self):
        if self.kind=='write':
            return self.row['name']+'  ←  '+self.value
        if self.kind=='scroll':
            return '↓' if self.value=='1' else '↑'
        return self.row['name']

def warm_morphology():
    if not hasattr(russian_case,'parser'):
        try:
            import pymorphy3
            russian_case.parser=pymorphy3.MorphAnalyzer()
        except Exception:
            russian_case.parser=None

def russian_case(label):
    """Only inflect a known unambiguous singular noun, never arbitrary UI text."""
    if not re.fullmatch('[а-я]{3,32}',label):
        return label
    try:
        warm_morphology()
        parser=russian_case.parser
        if not parser or not parser.word_is_known(label):
            return label
        forms={p.normal_form for p in parser.parse(label)
               if p.tag.POS=='NOUN' and p.tag.case=='accs' and p.tag.number=='sing'}
        return single(forms) or label
    except Exception:
        return label

def create_tab(clause):
    # Compare only complete requests. Never treat a tab title as creation.
    return bool(re.fullmatch(
        r'(?:(?:please )?(?:open|create|add) (?:a )?new tab|'
        r'(?:пожалуйста )?(?:открой(?:те)?|создай(?:те)?|добавь(?:те)?) (?:пожалуйста )?нов(?:ую|ый|ое) вкладк[уа](?: в браузере)?)(?: пожалуйста)?',
        clause))

def tab_peers(rows,parent):
    return [r for r in rows if r['parent']==parent and r['role']=='TabItem']

def added_tab(before,after):
    old={r.get('runtime') for r in before}
    new={r.get('runtime') for r in after}
    selected=single(r for r in after if r.get('selected'))
    return bool(selected and len(old)==len(before) and len(new)==len(after)==len(old)+1
                and old<new and None not in new and () not in new and selected.get('runtime') in new-old)

def resolve(clause,rows,private=False):
    """False means recognized but unsafe or unavailable. Never fall through to inference."""
    if withdrawn(clause):
        return False
    m=re.fullmatch(r'(нажми|кликни|click|press|включи|выключи|turn on|turn off) (?:на |the )?(?:кнопку |флажок |button )?(.+)',clause)
    if m:
        verb,label=m.groups()
        toggle=verb in ('включи','выключи','turn on','turn off')
        wanted='Toggle' if toggle else 'Invoke'
        roles=('CheckBox',) if toggle else ('Button','MenuItem','Hyperlink')
        labels={label,russian_case(label)}
        matches=[r for r in rows if r['role'] in roles and words(r['name']) in labels]
        if not matches:
            return None
        row=single(matches)
        if not row:
            return False
        if (private or not row['enabled'] or not row.get('runtime') or len(row['name'])>=100
                or wanted not in row['ops'] or (toggle and row.get('on') not in (0,1))):
            return False
        return Effect('toggle' if toggle else 'invoke',row,'1' if verb in ('включи','turn on') else '0',True)
    if create_tab(clause):
        button=single(r for r in rows if r['role']=='Button' and r['enabled']
                      and words(r['name']) in ('new tab','новая вкладка')
                      and 'Invoke' in r['ops'] and r.get('runtime') and not in_document(r,rows))
        if not button:
            return False
        peers=tab_peers(rows,button['parent'])
        if (not peers or not single(r for r in peers if r.get('selected'))
                or any(not r.get('runtime') or 'SelectionItem' not in r['ops'] for r in peers)):
            return False
        return Effect('create_tab',button)
    if clause in SCROLL:
        candidates=[r for r in rows if r['enabled'] and r.get('scroll',-1)>=0
                    and r['role'] in ('Document','DataGrid','List') and r.get('runtime')]
        docs=[r for r in candidates if r['role']=='Document']
        r=single(docs or candidates)
        return Effect('scroll',r,str(SCROLL[clause])) if r else False
    m=re.fullmatch(TAB,clause)
    if m:
        name=next(x for x in m.groups() if x)
        # A provider may append metadata. A whole leading title segment
        # can be proposed for review, never used for automatic dispatch.
        candidates=[r for r in rows if r['role']=='TabItem' and
                    (words(r['name'])==name or words(re.split(r'\s+[-–—|]\s+',r['name'],1)[0])==name)]
        r=single(candidates)
        if not r or len(r['name'])>=100:
            return False
        if not r or not r.get('runtime') or not r['enabled'] or r['ops']!=['SelectionItem']:
            return False
        # A document can advertise arbitrary tabs. Only consider peer strips
        # outside its subtree, physically above the content viewport.
        docs=[d for d in rows if d['role']=='Document']
        if not docs:
            return None  # The native control path has a separate Win32 check.
        peers=[p for p in rows if p['role']=='TabItem' and p['parent']==r['parent']]
        if (private or len(peers)<2 or sum(bool(p.get('selected')) for p in peers)!=1
                or any(in_document(p,rows) or p['box'][3]>min(d['box'][1] for d in docs) for p in peers)):
            return False
        return Effect('tab',r,review=words(r['name'])!=name)
    m=re.fullmatch(SELECT,clause)
    if m:
        r=named(rows,'ListItem',m[1])
        if not r or not r.get('runtime') or not r['enabled'] or 'SelectionItem' not in r['ops']:
            return False
        if not any(p['role'] in ('List','DataGrid') for p in ancestors(r,rows)):
            return False
        # List selection can run scripts or replace a multi-selection.
        return Effect('select',r,review=True)
    m=re.fullmatch(WRITE,clause)
    if m:
        value,name=[x for x in m.groups() if x]
        r=named(rows,'Edit',name)
        if (private or not r or not r.get('runtime') or not r['enabled'] or 'Value' not in r['ops']
                or len(value)>80 or len(r['name'])+len(value)>150 or not in_document(r,rows)):
            return False
        return Effect('write',r,value,True)
    if re.match(r'^(?:scroll|type|прокрути|введи|выдели|листай|пролистай)\b',clause):
        return False

def perform(view,watch,effect,valid,mark):
    row=effect.row
    kind=effect.kind
    el=view.refs[row['id']]
    if (tuple(el.GetRuntimeId())!=row['runtime'] or el.CurrentIsPassword or not el.CurrentIsEnabled
            or el.CurrentIsOffscreen or (el.CurrentName or '').strip()[:100]!=row['name']):
        return 'stale'
    if kind=='invoke':
        before=watch.state[1]
        action=get_pattern(el,'Invoke').Invoke
    elif kind=='toggle':
        pattern=get_pattern(el,'Toggle')
        if pattern.CurrentToggleState!=row['on']:
            return 'stale'
        if row['on']==int(effect.value):
            return 'already selected'
        action=pattern.Toggle
    elif kind=='create_tab':
        before=tab_peers(watch.state[1],row['parent'])
        action=get_pattern(el,'Invoke').Invoke
    elif kind=='write':
        pattern=get_pattern(el,'Value')
        if pattern.CurrentIsReadOnly or pattern.CurrentValue:
            return 'not empty or read only'
        action=lambda:pattern.SetValue(effect.value)
    elif kind=='scroll':
        pattern=get_pattern(el,'Scroll')
        direction=int(effect.value)
        start=pattern.CurrentVerticalScrollPercent
        if not pattern.CurrentVerticallyScrollable or abs(start-row['scroll'])>.01:
            return 'stale'
        if start==100 and direction==1 or start==0 and direction==-1:
            return 'already at edge'
        # UIA NoAmount horizontally, LargeIncrement or LargeDecrement vertically.
        action=lambda:pattern.Scroll(2,3 if direction>0 else 0)
    else:
        pattern=get_pattern(el,'SelectionItem')
        if pattern.CurrentIsSelected:
            return 'already selected'
        action=pattern.Select
    if not valid():
        return 'stale'
    mark('dispatch',operation=kind)
    action()
    for _ in range(10):
        if not watch.alive():
            return 'interrupted'
        time.sleep(.045)
        after=watch.snapshot()
        if kind=='invoke':
            from semantic import confirmed
            if confirmed(before,after,row,'Invoke') and watch.alive():
                mark('verified',operation=kind)
                return 'ok'
            continue
        current=single(r for r in after if r.get('runtime')==row['runtime'] and r['role']==row['role'])
        if not current:
            continue
        if kind=='toggle':
            if current.get('on')!=int(effect.value) or current['name']!=row['name']:
                continue
        elif kind=='create_tab':
            if not added_tab(before,tab_peers(after,current['parent'])):
                continue
        elif kind=='scroll':
            if 'scroll' not in current or (current['scroll']-start)*direction<=.01:
                continue
        elif kind=='write':
            field=view.refs[current['id']]
            if field.CurrentIsPassword or get_pattern(field,'Value').CurrentValue!=effect.value:
                continue
        elif current['name']!=row['name'] or not current.get('selected'):
            continue
        if not watch.alive():
            return 'interrupted'
        mark('verified',operation=kind)
        return 'ok'
    return 'unverified'
