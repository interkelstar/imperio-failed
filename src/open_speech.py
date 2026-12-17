"""Open-vocabulary local second pass, with streaming Vosk remaining independent."""
from speech import ROOT

class Revision:
    def __init__(self):
        from faster_whisper import WhisperModel
        self.model=WhisperModel(str(ROOT/'.local/asr'),device='cpu',compute_type='int8',
                                cpu_threads=5,local_files_only=True)

    def decode(self,pcm,lang,beam=2):
        import numpy as np
        samples=np.frombuffer(pcm,dtype=np.int16).astype('float32')/32768
        if not len(samples) or np.max(np.abs(samples))<.01:
            return ''
        segments,_=self.model.transcribe(samples,language=lang,beam_size=beam,condition_on_previous_text=False)
        return ' '.join(s.text.strip() for s in segments)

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
