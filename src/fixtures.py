"""Test-only local speech synthesis. No microphone."""
import ctypes as c
import audioop
import espeakng_loader as e
import time
from speech import Model, Decoder

lib = e.load_library()
rate = lib.espeak_Initialize(2, 0, e.get_data_path().encode(), 0)
frames = []
@c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)
def collect(ptr, n, events):
    if ptr:
        frames.append(c.string_at(ptr,n*2))
    return 0
lib.espeak_SetSynthCallback(collect)

def synth(lang, text, speed=150):
    frames.clear()
    assert lib.espeak_SetVoiceByName(lang.encode()) == 0
    lib.espeak_SetParameter(1,speed,0)
    data = text.encode()
    assert lib.espeak_Synth(data,len(data)+1,0,1,0,1,0,0) == 0
    return audioop.ratecv(b''.join(frames),2,1,rate,16000,None)[0]

cases = {'ru':['открой загрузки','открой загрузки и покажи последний пэ дэ эф нет второй','открой настройки блютуз','открой калькулятор','открой блокнот','открой загрузки покажи второй документ'],
         'en':['open downloads','open downloads and show the latest PDF no the second PDF','open calculator','open bluetooth settings'],
         'pl':['otwórz pobrane','otwórz kalkulator']}
if __name__ == '__main__':
    for lang, texts in cases.items():
        t=time.perf_counter()
        m=Model(lang)
        print(lang,'load',round(1000*(time.perf_counter()-t)))
        for text in texts:
            a=synth(lang,text)
            t=time.perf_counter()
            d=Decoder(m)
            first=None
            for i in range(0,len(a),1280):
                p=d.feed(a[i:i+1280])
                if p and not first:
                    first=i//32+40
            print(first,round(1000*(time.perf_counter()-t)),d.feed(None))
