"""Policy checks over provider capabilities, independent of application or fixture names."""
from effects import resolve,perform
from live import norm
from types import SimpleNamespace
from unittest.mock import patch

def node(i,role,name,parent=0,**attrs):
    return dict(id=i,role=role,name=name,runtime=(i,),parent=parent,enabled=True,**attrs)

doc=node(1,'Document','Content',box=[0,80,900,600],scroll=10)
a=node(2,'TabItem','Ocean',selected=True,ops=['SelectionItem'],box=[0,0,180,60])
b=node(3,'TabItem','Lake',selected=False,ops=['SelectionItem'],box=[200,0,380,60])
field=node(4,'Edit','Color',1,ops=['Value'])
rows=[doc,a,b,field]
from effects import added_tab
create=node(7,'Button','New Tab',ops=['Invoke'])
assert not resolve('open a new tab',rows+[create]).review
assert not resolve('открой новую вкладку',rows+[create]).review
assert not resolve('не открывай новую вкладку',rows+[create])
assert not resolve('open a new tab',rows+[create,dict(create,id=8)])
assert not resolve('open a new tab',rows+[dict(create,parent=1)])
assert not resolve('open a new tab',[create])
assert not added_tab([a,b],[a,b])
assert not added_tab([a,b],[a,b,dict(b,runtime=(6,))])
assert added_tab([a,b],[dict(a,selected=False),b,dict(a,runtime=(6,))])
label=node(8,'CheckBox','Сетка',ops=['Toggle'],on=0)
assert resolve('включи сетку',rows+[label]).kind=='toggle'
assert not resolve('не включи сетку',rows+[label])
assert not resolve('включи сетку',rows+[label,dict(label,id=9,name='Сетку')])
assert not resolve('включи сетку',rows+[label],True)
assert not resolve('нажми кнопку архив',rows+[dict(label,role='Button',name='Архив',ops=[])])
from live import agrees,scoped_clause
assert agrees(['открой новое вкладку'],'Открой новую вкладку.',True)
assert not agrees(['открой новое вкладку'],'Не открывай новую вкладку.',True)
assert not agrees(['прокрути вниз'],'Прокрути вверх.',True)
assert not agrees(['прокрути вниз'],'Не прокрути вниз.',True)
with patch('psutil.Process') as proc:
    proc.return_value.name.return_value='other.exe'
    assert not scoped_clause('открой новую вкладку в хроме',SimpleNamespace(pid=1))
tab='switch to tab lake'
assert not resolve(tab,rows).review
assert not resolve('перейди на вкладку lake',rows).review
assert not resolve(tab,rows,True)
assert not resolve(tab,[doc,a,dict(b,parent=1)])
assert not resolve(tab,[doc,a,dict(b,ops=['Invoke'])])
assert not resolve(tab,[doc,a,dict(b,box=[0,85,200,140])])
assert not resolve(tab,[doc,a,dict(b,name='Lake view')])
extra=dict(b,id=6,name='Lake — another view')
assert resolve(tab,[doc,a,extra]).review
assert not resolve(tab,rows+[extra])
assert not resolve('scroll down',[doc,dict(doc,id=7)])
assert not resolve('прокрути вверх',[dict(doc,enabled=False)])
assert not resolve('не прокрути вниз',rows)
assert resolve('прокрути вниз',rows).value=='1'
assert not resolve('введи свет в поле color',rows,True)
assert not resolve('type red into color',[doc,dict(field,parent=0)])
assert not resolve('type red into color',rows+[dict(field,id=6)])
write=resolve(norm('Type Red into Color'),rows)
assert write.review and write.value=='red'
listing=node(7,'List','Items')
entry=node(8,'ListItem','Cloud',7,ops=['Toggle','SelectionItem','Invoke'])
assert resolve('select cloud',[listing,entry]).review
assert not resolve('выдели cloud',[entry])
assert not resolve('select cloud',[listing,dict(entry,ops=['Invoke'])])
el=SimpleNamespace(GetRuntimeId=lambda:(4,),CurrentIsPassword=False,CurrentIsEnabled=True,
                   CurrentIsOffscreen=False,CurrentName='Color')
view=SimpleNamespace(refs={4:el})
def reject(*args,**kwargs):
    raise AssertionError('unexpected dispatch')
with patch('effects.get_pattern') as api:
    api.return_value=SimpleNamespace(CurrentIsReadOnly=False,CurrentValue='existing')
    assert perform(view,None,write,lambda:True,reject)=='not empty or read only'
    api.return_value.CurrentValue=''
    assert perform(view,None,write,lambda:False,reject)=='stale'
    el.CurrentName='Changed'
    assert perform(view,None,write,lambda:True,reject)=='stale'
    el.CurrentName='Color'
    el.CurrentIsPassword=True
    assert perform(view,None,write,lambda:True,reject)=='stale'
print('PASS duplicate names, tab geometry, operation isolation, protected fields, stale dispatch')


# A different second transcript must never silently promote a proposal.
from audio import Session
from live import live
for mode in ('approve','change','cancel','veto'):
    s=Session(None,None,b'')
    s.goal=s.beam_final='uncertain words'
    s.stream_final='scroll down'
    if mode=='veto':
        s.goal=s.beam_final='do not scroll down'
    s.finished.set()
    watch=SimpleNamespace(state=[1,rows,None],snapshot=lambda:rows,alive=lambda:not s.cancel.is_set())
    gates=[]
    def report(status,message,gate=None):
        if gate:
            gates.append(message)
            if mode=='change':
                watch.state[0]+=1
            if mode=='cancel':
                s.abort()
            gate.set()
    with patch('live.Watch') as observer,patch('live.perform',return_value='ok') as dispatch:
        observer.return_value.__enter__.return_value=watch
        live(s,SimpleNamespace(private=False),None,report)
        assert gates==([] if mode=='veto' else ['↓'])
        assert dispatch.call_count==int(mode=='approve')
print('PASS alternate proposal review, veto and invalidation')
