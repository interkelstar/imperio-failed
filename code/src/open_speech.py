"""Open-vocabulary local second pass, with streaming Vosk remaining independent."""
from speech import ROOT

class Revision:
    def __init__(self,path=None):
        import threading
        from faster_whisper import WhisperModel
        self.window=window=threading.local()

        class ShortUtteranceModel(WhisperModel):
            def encode(self,features):
                # CTranslate2 accepts shorter encoder sequences. Never remove real audio.
                frames=getattr(window,'frames',None)
                if frames:
                    features=features[..., :frames].copy()
                return super().encode(features)

        self.model=ShortUtteranceModel(str(path or ROOT/'.local/asr'),device='cpu',compute_type='int8',
                                cpu_threads=5,local_files_only=True)

    def decode(self,pcm,lang,beam=2,short=True,preview=False):
        import numpy as np
        samples=np.frombuffer(pcm,dtype=np.int16).astype('float32')/32768
        if not len(samples) or np.max(np.abs(samples))<.01:
            return ''
        self.window.frames=None
        if short and lang in ('ru','en') and len(samples)<=7*16000:
            self.window.frames=600 if len(samples)<=5*16000 else 800
        try:
            options=dict(temperature=0.0,max_new_tokens=48) if preview else {}
            segments,_=self.model.transcribe(samples,language=lang,beam_size=beam,condition_on_previous_text=False,**options)
            return ' '.join(s.text.strip() for s in segments)
        finally:
            self.window.frames=None

if __name__=='__main__':
    import time,audioop
    from speech import Model, Decoder
    from piper import PiperVoice
    v=PiperVoice.load(str(ROOT/'.local/voice.onnx'))
    vosk=Model('ru')
    whisper=Revision()
    for s in ['Открой настройки и включи звуковые эффекты','Найди самый дешёвый вариант','Объясни ошибку подключения к серверу','Открой настройки Bluetooth и подключи Pixel Buds']:
        pcm=audioop.ratecv(b''.join(x.audio_int16_bytes for x in v.synthesize(s)),2,1,22050,16000,None)[0]
        print(s)
        t=time.perf_counter()
        d=Decoder(vosk,True)
        d.feed(pcm)
        print(d.feed(None),round(1000*(time.perf_counter()-t)))
        t=time.perf_counter()
        print(whisper.decode(pcm,'ru'),round(1000*(time.perf_counter()-t)))
