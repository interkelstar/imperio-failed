"""Incremental, local PCM decoder. One model per selected language."""
import ctypes as c
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = {'ru':'ru-0.22', 'en':'en-us-0.15', 'pl':'pl-0.22'}
dll = c.CDLL(str(ROOT/'bin/libvosk.dll'))
P, S = c.c_void_p, c.c_char_p
def bind(name, result, *args):
    f = getattr(dll, 'vosk_' + name)
    f.argtypes, f.restype = args, result
    return f

bind('set_log_level', None, c.c_int)(-1)
load = bind('model_new', P, S)
release = bind('model_free', None, P)
from commands import VOCAB
create = bind('recognizer_new_grm', P, P, c.c_float,S)
unrestricted = bind('recognizer_new', P, P, c.c_float)
destroy = bind('recognizer_free', None, P)
accept = bind('recognizer_accept_waveform', c.c_int, P, S, c.c_int)
partial = bind('recognizer_partial_result', S, P)
segment = bind('recognizer_result', S, P)
final = bind('recognizer_final_result', S, P)

class Model:
    def __init__(self, lang):
        self.lang = lang
        self.ptr = load(str(ROOT/('.local/vosk-model-small-' + MODELS[lang])).encode())
        if not self.ptr:
            raise RuntimeError("Model unavailable")
    def __del__(self):
        if getattr(self,'ptr',None):
            release(self.ptr)

class Decoder:
    def __init__(self, model, free=False):
        self.model = model
        self.ptr = (unrestricted(model.ptr,16000) if free else
                    create(model.ptr,16000,json.dumps([VOCAB[model.lang],'[unk]'],ensure_ascii=False).encode()))
        if not self.ptr:
            raise RuntimeError("Decoder unavailable")
        self.prefix = ''
    def feed(self, pcm):
        if pcm is None:
            return (self.prefix + json.loads(final(self.ptr))['text']).strip()
        n = accept(self.ptr,pcm,len(pcm))
        if n < 0:
            raise RuntimeError("Decode failed")
        if n:
            self.prefix += json.loads(segment(self.ptr))['text'] + ' '
            return self.prefix.strip()
        return (self.prefix + json.loads(partial(self.ptr))['partial']).strip()
    def __del__(self):
        if getattr(self,'ptr',None):
            destroy(self.ptr)

