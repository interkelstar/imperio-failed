"""One unspliced take per request. Regenerate only for a long internal silence."""
import audioop
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
if __name__ != '__main__' or len(sys.argv) != 4 or sys.argv[1] != '--render' or not sys.flags.isolated:
    raise SystemExit('Explicit isolated synthesis required')
if Path(sys.executable).resolve() != ROOT / '.local/py/python.exe':
    raise RuntimeError('Development Piper only')
sys.path[:0] = [str(HERE), str(ROOT / 'bench/acceptance')]
from route import CASES
import onnxruntime as ort
from piper import PiperVoice
from piper.config import SynthesisConfig

ort.set_seed(int(sys.argv[2]))
voice = PiperVoice.load(sys.argv[3])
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
        # All takes use native synthesis at a duration scale in [0.80, 1.04].
        # No ASR, host result or perceptual preference participates in selection.
        best = None
        if not .80 <= case.speed <= 1.04:
            raise RuntimeError('Unreserved speech rate')
        for factor in (1, .98, .96, .94, .92, .90, .88, .86, .84, .82, .80, .80):
            scale = max(.80, round(case.speed * factor, 4))
            clip, details = synthesize(phrase, scale)
            quiet.append(details['longest_quiet_ms'])
            if details['chunks'] == 1 and (best is None or quiet[-1] < best[0]):
                best = (quiet[-1], scale, clip, details)
            if details['chunks'] == 1 and quiet[-1] <= 300:
                details.update(render_scale=scale, quiet_attempts=quiet)
                samples[key] = clip, details
                break
        else:
            if best is None:
                raise RuntimeError('No single-take synthesis')
            # Keep the item and make any overshoot independently identifiable
            # in the reported quiet-duration distribution and separate stratum.
            _, scale, clip, details = best
            details.update(render_scale=scale, quiet_attempts=quiet, outside_bound=True)
            samples[key] = clip, details
    speech, info = samples[key]
    if case.gap or info['chunks'] != 1:
        raise RuntimeError('Continuous speech must be a single unbroken synthesis')
    # Pad the very last packet only. Measure before appending those samples.
    padded = speech + bytes(-len(speech) % 1280)
    pcm[case.key] = [b64encode(padded).decode(), len(speech)/32, len(speech)/32,
                     [info]]
sys.stdout.buffer.write(json.dumps(pcm).encode('ascii'))
