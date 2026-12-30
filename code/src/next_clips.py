"""Reproducible Russian PCM stimuli. Never read or save microphone data."""
import audioop
from functools import lru_cache
from piper import PiperVoice
from speech import ROOT

CHAIN = ('Открой новую вкладку', 'вернись на прошлую', 'листай вниз',
         'ещё', 'стоп', 'чуть выше')
CASES = {
    'linked': ('Открой новую вкладку и вернись на прошлую, листай вниз, ещё, стоп, чуть выше.',),
    'paused': CHAIN,
    'alternate': ('Создай вкладку', 'переключись на предыдущую вкладку', 'прокрути вниз', 'остановись', 'немного вверх'),
    'negative': ('Не открывай вкладку',),
    'replace': ('Открой новую вкладку, нет, прокрути вниз', 'стоп'),
    'sound': ('Включи звук',),
    'digest': ('Включи звук, нет, сводку',),
    'cancel': ('Открой новую вкладку',),
    'release': ('Листай вниз',),
    'vague': ('Открой пожалуйста',),
    'quoted': ('Напиши слова открой новую вкладку',),
}

@lru_cache(maxsize=1)
def voice():
    import onnxruntime
    onnxruntime.set_seed(2026)
    return PiperVoice.load(str(ROOT / '.local/voice.onnx'))

@lru_cache(maxsize=32)
def phrase(text):
    v = voice()
    data = b''.join(c.audio_int16_bytes for c in v.synthesize(text))
    return audioop.ratecv(data, 2, 1, v.config.sample_rate, 16000, None)[0]

def clip(name, pause=250):
    return bytes(32*pause).join(map(phrase, CASES[name]))

def voiced_end(pcm):
    return max(i + 10 for i in range(0, len(pcm)//32, 10)
               if audioop.rms(pcm[i*32:(i+10)*32], 2) > 100)

if __name__ == '__main__':
    from speech import Model, Decoder
    from open_speech import Revision
    import time
    model = Model('ru')
    review = Revision(ROOT / '.local/small')
    for name in CASES:
        pcm = clip(name)
        print(name, len(pcm)//32, voiced_end(pcm), flush=True)
        d = Decoder(model, True)
        last = ''
        for i in range(0, len(pcm), 1280):
            words = d.feed(pcm[i:i+1280])
            if words != last:
                print(i//32 + 40, words)
                last = words
        print('vosk', d.feed(None))
        t = time.monotonic()
        print('small', review.decode(pcm, 'ru', preview=True), round(1000*(time.monotonic()-t)), flush=True)
