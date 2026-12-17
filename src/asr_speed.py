"""Offline paired short-utterance evaluation. No microphone or window access."""
import audioop
import time
from pathlib import Path
from open_speech import Revision
from piper import PiperVoice
import pywin32_bootstrap
import win32com.client as com

def fixtures():
    for name in ('clip2','speed','clip0','clip1'):
        f=Path('.local/'+name+'.pcm')
        if f.exists():
            yield 'ru',name,f.read_bytes()
    v=PiperVoice.load('.local/voice.onnx')
    for i,phrase in enumerate(['Покажи статистику','Открой настройки и включи ночную тему',
            'Открой настройки Bluetooth и подключи Pixel Buds','Нет, отмена',
            'Включи звук, нет, не включай звук','Объясни ошибку подключения к серверу',
            'Найди самый дешёвый вариант','Открой настройки и покажи сетку']):
        f=Path('.local/asr-ru-'+str(i)+'.pcm')
        if not f.exists():
            f.write_bytes(audioop.ratecv(b''.join(x.audio_int16_bytes for x in v.synthesize(phrase)),2,1,22050,16000,None)[0])
        yield 'ru',phrase,f.read_bytes()
    extended=Path('.local/extended.pcm')
    if extended.exists():
        yield 'ru','Открой настройки и включи звуковые эффекты, пожалуйста',extended.read_bytes()
    from piper import SynthesisConfig
    for i,phrase in enumerate([
            'Покажи список загрузок и найди второй по дате документ',
            'Открой параметры экрана и покажи текущую частоту обновления',
            'Открой настройки и включи звук, нет, отмени последнее действие',
            'Покажи список приложений и проверь, какие из них сейчас запущены',
            'Открой папку с документами и найди отчёт за прошлую неделю']):
        f=Path('.local/asr-long-'+str(i)+'.pcm')
        if not f.exists():
            signal=b''.join(x.audio_int16_bytes for x in v.synthesize(phrase,syn_config=SynthesisConfig(length_scale=1.35)))
            f.write_bytes(audioop.ratecv(signal,2,1,22050,16000,None)[0])
        yield 'ru',phrase,f.read_bytes()
    voice=com.Dispatch('SAPI.SpVoice')
    for phrase in ['Show the usage statistics','Open preferences and enable sound effects',
                   'Open settings and turn on the night theme','Cancel that','Do not change anything']:
        stream=com.Dispatch('SAPI.SpMemoryStream')
        stream.Format.Type=18
        voice.AudioOutputStream=stream
        voice.Speak(phrase)
        yield 'en',phrase,bytes(stream.GetData())

if __name__=='__main__':

    import re,statistics
    w=Revision()
    results={False:[],True:[]}
    for lang,label,p in fixtures():
        expected='Открой настройки и включи звуковые эффекты' if label in ('clip2','speed','clip0','clip1') else label
        for short in (False,True):
            t=time.perf_counter()
            text=w.decode(p,lang,short=short)
            ms=round(1000*(time.perf_counter()-t))
            normalize=lambda s:re.findall(r'\w+',s.casefold().replace('ё','е'))
            exact=normalize(text)==normalize(expected)
            results[short].append((ms,exact))
            print(short,label,ms,exact,text,flush=True)
    for short,rows in results.items():
        print('short',short,'median',statistics.median(t for t,_ in rows),'exact',sum(ok for _,ok in rows),len(rows))
