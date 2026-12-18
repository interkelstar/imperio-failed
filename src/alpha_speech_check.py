"""Compare local decoders on synthetic clips only."""
from transfer_check import audio
from open_speech import Revision
from reconcile import SMALL,navigation_speech,preserve_veto
from speech import Model,Decoder
from effects import words
import time,statistics
samples=['Открой новую вкладку','Открой новую вкладку в хроме','Создай новую вкладку','Не открывай новую вкладку','Перейди на вкладку музыка','Открой калькулятор','Прокрути вниз','Открой настройки Bluetooth','Открой новую вкладку в браузере','Покажи историю','Пожалуйста открой новую вкладку','Открой календарь хотя нет лучше открой журнал']
clips=[audio('ru',s) for s in samples]
stream=Model('ru')
hypotheses=[]
for clip in clips:
    d=Decoder(stream,True)
    for i in range(0,len(clip),1280):
        d.feed(clip[i:i+1280])
    hypotheses.append(d.feed(None))
for path in [None,SMALL]:
    model=Revision(path)
    for beam in (2,1):
        times=[]
        correct=fused=0
        for s,clip,draft in zip(samples,clips,hypotheses):
            t=time.perf_counter()
            result=model.decode(clip,'ru',beam)
            times.append(round(1000*(time.perf_counter()-t)))
            merged,_=preserve_veto(result,draft,navigation_speech(result,draft))
            fused+=words(merged)==words(s)
            if words(s)==words(result):
                correct+=1
            else:
                print(result,flush=True)
        print("Small" if path else "Base",beam,'raw',correct,'combined',fused,statistics.median(times),flush=True)
