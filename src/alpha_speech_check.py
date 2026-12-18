"""Compare local decoders on synthetic clips only."""
from transfer_check import audio
from open_speech import Revision
from reconcile import SMALL
from effects import words
import time,statistics
samples=['Открой новую вкладку','Открой новую вкладку в хроме','Создай новую вкладку','Не открывай новую вкладку','Перейди на вкладку музыка','Открой калькулятор','Прокрути вниз','Открой настройки Bluetooth','Открой новую вкладку в браузере','Покажи историю','Пожалуйста открой новую вкладку','Открой календарь хотя нет лучше открой журнал']
clips=[audio('ru',s) for s in samples]
for path in [None,SMALL]:
    model=Revision(path)
    for beam in (2,1):
        times=[]
        correct=0
        for s,clip in zip(samples,clips):
            t=time.perf_counter()
            result=model.decode(clip,'ru',beam)
            times.append(round(1000*(time.perf_counter()-t)))
            if words(s)==words(result):
                correct+=1
            else:
                print(result,flush=True)
        print("Small" if path else "Base",beam,correct,statistics.median(times),flush=True)
