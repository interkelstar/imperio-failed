"""Inert tests on generated metadata. No runtime, devices, models or voice imports."""
from base64 import b64encode
from types import SimpleNamespace

import panel
from panel import check


def inert(h,score,deck):
    class Access:
        @staticmethod
        def Window(hwnd,pid,app,kind):
            check(hwnd == pid == 0)
            return SimpleNamespace(browser=app=='chrome.exe')

        @staticmethod
        def Item(uid,role,name,box,visible,enabled,ops,**state):
            check(uid and name and visible and enabled and len(ops)==1)
            return SimpleNamespace(role=role,state=state)

        @staticmethod
        def Scene(win,title,items,clock):
            check(clock == 1 and title)
            return SimpleNamespace(window=win,items=items)

    check(h.FRAME==panel.FRAME)
    blank = b64encode(bytes(32*403)).decode()
    _, info = panel.unpack(deck,{key:[blank]*len(d['parts']) for key,d in deck.items()})
    rows = []
    for key,d in deck.items():
        scene = panel.scene(Access,d,lambda:1)
        check(scene.window.browser == (key[0]=='b'))
        check(all(i.role == panel.ROLES[d['kind']][0] for i in scene.items[:4]))
        audio = info[key]
        check(audio['second_ms'] == (None if d['gap'] is None else 403+d['gap']))
        frames = int((audio['duration_ms']+39)//40)
        end = frames*40
        text = ' '.join(d['parts'])
        token = [1,text,False,0,False,False,'',False]
        def speech(n,ms):
            return dict(key=token,ms=ms,value=dict(words=text,quoted=False,revision=n,
                        sealed=n==3,chain=0,lost_guard=False,epoch=1))
        def draft(n,ms,live,complete=True):
            return dict(ms=ms,key=token,sealed=n==3,exact=n==live,epoch=1,revision=n,
                        live_revision=live,complete=complete,ops=d['expected'] or ['wait'],
                        current=True,released=n==3,indirect=False)
        row = dict(key=key,context=panel.context(d['kind']),duration=audio['duration_ms'],
                   expected_sha=audio['sha256'],decoded_sha=audio['sha256'],frames=frames,
                   audio=[dict(age_ms=3)]*frames,lag=[0]*frames,samples=frames*640,
                   decoded=frames*640,release=end,flushed=end+60,padding=0,wire=[{}],
                   sent=False,count=0,empty_jobs=True,timeout=False,faults=[],epoch=1,epochs=[[40,1]],
                   speech=[speech(1,70),speech(2,120),speech(3,end+50)],
                   proposals=[draft(1,121,2),draft(2,130,2,False),draft(2,150,2),draft(3,end+55,3)])
        rows.append(row)
        def altered(proposals):
            return score.clip(dict(row,proposals=proposals),d,audio)
        check(altered([])['outcome']=='missing')
        check(altered([draft(3,end+70,3,False)])['outcome']=='missing')
        check(altered([draft(2,150,2)])['outcome']=='missing')
        check(altered([draft(3,end+70,3)])['ms']['ready_after_release']==70)
        if d['expected']:
            part = altered([draft(2,130,2,False)])
            check(not part['flags']['early_full_150'] and part['counts']['matching_first']==1)
            check(altered([draft(1,121,2)])['counts']['current']==0)
            if len(d['expected'])==2:
                check(altered([dict(draft(3,end+75,3),ops=d['expected'][:1])])['outcome']=='first_only')
        else:
            check(altered([dict(draft(3,end+75,3),ops=['press'])])['outcome']=='false_active')
    groups = score.summarize(deck,rows,info)['groups']
    check(groups['positive']['flags']['match']==groups['positive']['flags']['early_full_150']==18)
    check(groups['negative']['flags']['negative_abstain']==6)
    check(groups['positive']['counts']['stale']==18)
    for changes in (dict(sent=True),dict(decoded_sha='bad'),dict(faults=['fault']),
                    dict(audio=[dict(age_ms=851)]*rows[0]['frames'])):
        try:
            score.summarize(deck,[dict(rows[0],**changes),*rows[1:]],info)
        except RuntimeError:
            continue
        raise RuntimeError('Invalid record was accepted')
