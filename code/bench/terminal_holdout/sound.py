"""One synthesis call per continuous request. No inner padding or editing."""
import audioop
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ != '__main__' or sys.argv[1:] != ['--render'] or not sys.flags.isolated:
    raise SystemExit('Explicit isolated synthesis required')
if Path(sys.executable).resolve() != ROOT / '.local/py/python.exe':
    raise RuntimeError('Development Piper only')
sys.path[:0] = [str(HERE), str(ROOT / 'bench/acceptance')]
from route import CASES
import onnxruntime as ort
from piper import PiperVoice
from piper.config import SynthesisConfig

ort.set_seed(843215)
voice = PiperVoice.load(str(ROOT / '.local/voice.onnx'))
pcm, samples = {}, {}


def synthesize(phrase, speed):
    chunks = list(voice.synthesize(phrase, SynthesisConfig(length_scale=speed)))
    raw = b''.join(chunk.audio_int16_bytes for chunk in chunks)
    wave = audioop.ratecv(raw, 2, 1, voice.config.sample_rate, 16000, None)[0]
    activity = [audioop.rms(wave[i:i+320], 2) > 100 for i in range(0, len(wave), 320)]
    start = activity.index(True)
    end = len(activity) - activity[::-1].index(True)
    clip = wave[start*320:end*320]
    longest = quiet = 0
    for voiced in activity[start:end]:
        quiet = 0 if voiced else quiet + 10
        longest = max(longest, quiet)
    # Preserve only a 10 ms synthetic voice-activity bitmap for timing.
    active = ''.join('1' if flag else '0' for flag in activity[start:end])
    return clip, dict(chunks=len(chunks), longest_quiet_ms=longest, activity_10ms=active,
                      duration_ms=len(clip)/32, sha256=sha256(clip).hexdigest())


for case in CASES:
    phrase, = case.phrase
    key = (phrase, case.speed)
    if key not in samples:
        samples[key] = synthesize(phrase, case.speed)
    speech, info = samples[key]
    if case.gap or info['chunks'] != 1:
        raise RuntimeError('Continuous speech must be a single unbroken synthesis')
    # Pad the very last packet only. Measure before appending those samples.
    padded = speech + bytes(-len(speech) % 1280)
    pcm[case.key] = [b64encode(padded).decode(), len(speech)/32, len(speech)/32,
                     [info]]
sys.stdout.buffer.write(json.dumps(pcm).encode('ascii'))
