"""One unspliced take per request. Regenerate only for a long internal silence."""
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


def offline(event, _):
    if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
        raise OSError('Offline synthesis only')


sys.addaudithook(offline)
model = ROOT / '.local/voices/denis/ru_RU-denis-medium.onnx'
config = model.with_suffix('.onnx.json')
model_sha = sha256(model.read_bytes()).hexdigest()
config_sha = sha256(config.read_bytes()).hexdigest()
if (model_sha != '15fab56e11a097858ee115545d0f697fc2a316c41a291a5362349fb870411b0a'
        or config_sha != '831c860dac0b5073eaa81610a0a638ec23d90a6cf8e5f871b4485c2cec3767c8'):
    raise RuntimeError('Unexpected Denis voice or configuration')

import onnxruntime as ort
from piper import PiperVoice
from piper.config import SynthesisConfig

ort.set_seed(1531907)
voice = PiperVoice.load(str(model), config_path=str(config))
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
    return clip, dict(chunks=len(chunks), longest_quiet_ms=longest,
                      duration_ms=len(clip)/32, sha256=sha256(clip).hexdigest())


for case in CASES:
    phrase, = case.phrase
    key = (phrase, case.speed)
    if key not in samples:
        # Select the first single take in the requested acoustic range.
        # Neither the application nor any speech decoder sees discarded renders.
        quiet = []
        for factor in (1, .95, .90, .85, .80, .80):
            scale = round(case.speed * factor, 4)
            clip, details = synthesize(phrase, scale)
            quiet.append(details['longest_quiet_ms'])
            if details['chunks'] == 1 and quiet[-1] <= 300:
                details.update(render_scale=scale, quiet_attempts=quiet,
                               model_sha256=model_sha, config_sha256=config_sha)
                samples[key] = clip, details
                break
        else:
            raise RuntimeError('No unspliced take within the acoustic bound')
    speech, info = samples[key]
    if case.gap or info['chunks'] != 1:
        raise RuntimeError('Continuous speech must be a single unbroken synthesis')
    # Pad the very last packet only. Measure before appending those samples.
    padded = speech + bytes(-len(speech) % 1280)
    pcm[case.key] = [b64encode(padded).decode(), len(speech)/32, len(speech)/32,
                     [info]]
sys.stdout.buffer.write(json.dumps(pcm).encode('ascii'))
