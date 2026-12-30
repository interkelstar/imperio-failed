"""Read-only review of Imperio Next. Synthetic audio, one disposable test browser."""
from next_core import Models, Session
from next_clips import phrase, voiced_end
from next_browser import Browser
from next_intent import read
from PySide6.QtWidgets import QApplication
import json,time
app=QApplication([])
def run(b,m,name,parts,pause=250,extra=100):
    data=bytes(32*pause).join(phrase(x) for x in parts)
    end=voiced_end(data)
    # release at a packet boundary, with the same words each time
    ms=40*((end+extra+39)//40)
    pcm=data[:ms*32].ljust(ms*32,b'\0')
    before=b.oracle()
    events=[]
    def report(ev,v):
        if ev in ('effect','error','review'): events.append([round(1000*(time.monotonic()-start)),ev,v])
    x=Session(b,m,report)
    start=time.monotonic()
    x.begin()
    try:
        for i in range(0,len(pcm),1280):
            time.sleep(max(0,(i+1280)/32000+start-time.monotonic()))
            x.feed(pcm[i:i+1280])
            if x.done.is_set():break
        x.release()
        if not x.done.wait(4):raise RuntimeError('timeout')
        time.sleep(.45)
        after=b.oracle()
        print(json.dumps(dict(case=name,source=parts,last_voice=end,release=ms,asr=x.words,events=events,unclear=x.draft.unclear,error=x.error,
           before=[before.selected,before.count,before.y],after=[after.selected,after.count,after.y]),ensure_ascii=False),flush=True)
    finally:
        x.cancel()
m=Models(giga=True)
try:
    cases=[
        ('short',['Листай вниз'],250,80),
        ('hold',['Листай вниз'],250,1320),
        ('short_step',['Немного ниже'],250,80),
        ('natural',['Покрути страничку немного вниз'],250,200),
        ('normal',['Покажи, что там ниже'],250,300),
        ('repair',['Листай вниз','нет, вверх','стоп'],550,320),
        ('recover',['Не открывай вкладку','теперь чуть ниже'],900,240),
        ('delay',['Пожалуйста, открой ещё одну вкладку','а теперь вернись на предыдущую вкладку'],450,240),
        ('last',['Открой новую вкладку'],250,80)]
    for _,ps,_,_ in cases:
        for p in ps: phrase(p)
    b=Browser()
    try:
        time.sleep(.45)
        for args in cases:
            if not b.focused():break
            run(b,m,*args)
    finally: b.close()
finally: m.close()
