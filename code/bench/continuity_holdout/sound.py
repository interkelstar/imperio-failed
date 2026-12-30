"""Render unique clips once and compose the test streams entirely in memory."""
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
from held import CASES
import onnxruntime as ort
from piper import PiperVoice
from piper.config import SynthesisConfig

ort.set_seed(253107)
voice = PiperVoice.load(str(ROOT / '.local/voice.onnx'))
pcm, samples = {}, {}
for case in CASES:
    clips = []
    for phrase in case.phrase:
        key = (phrase, case.speed)
        if key not in samples:
            cfg = SynthesisConfig(length_scale=case.speed)
            raw = b''.join(chunk.audio_int16_bytes for chunk in voice.synthesize(phrase, cfg))
            wave = audioop.ratecv(raw, 2, 1, voice.config.sample_rate, 16000, None)[0]
            voiced = [i for i in range(0, len(wave), 320) if audioop.rms(wave[i:i+320], 2) > 100]
            samples[key] = wave[voiced[0]:voiced[-1]+320]
        clips.append(samples[key])
    stream = bytes(32*case.gap).join(clips)
    padded = stream + bytes(-len(stream) % 1280)
    pcm[case.key] = [b64encode(padded).decode(), len(clips[0])/32, len(stream)/32,
                     [sha256(clip).hexdigest() for clip in clips]]
sys.stdout.buffer.write(json.dumps(pcm).encode('ascii'))
