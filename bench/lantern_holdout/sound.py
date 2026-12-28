"""Reproduce the earliest in-range single take for each sealed synthetic voice."""
from base64 import b64decode, b64encode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
DEV = ROOT/'.local/py/python.exe'
VOICES = {
    'a': ('voice.onnx', '4b728cb782e535c3042df35a7f29c08a720e72ceb3ad681d5bc786db4011fadd',
          'f525573fbc96f2f8c07cb4a1299496bd1aee3b807c81a27f408a6a282310491f'),
    'b': ('voices/denis/ru_RU-denis-medium.onnx',
          '15fab56e11a097858ee115545d0f697fc2a316c41a291a5362349fb870411b0a',
          '831c860dac0b5073eaa81610a0a638ec23d90a6cf8e5f871b4485c2cec3767c8'),
}


def synthesize(suite, output, write, check):
    results, details = {}, {}
    for voice in VOICES:
        rows = [(k, t['words'], t['rate']) for k, t in suite.TASKS.items() if t['voice'] == voice]
        data = subprocess.run([DEV, '-I', '-B', '-X', 'utf8', Path(__file__).resolve(), '--render', voice],
                              check=True, input=json.dumps(rows).encode(), capture_output=True,
                              creationflags=subprocess.CREATE_NO_WINDOW, timeout=160)
        clips = json.loads(data.stdout)
        check(list(clips) == [r[0] for r in rows], 'Changed synthesis order')
        for key, (base64, attempts) in clips.items():
            details[key] = dict(voice=voice, attempts=attempts)
            if not base64:
                continue
            pcm = b64decode(base64, validate=True)
            end = len(pcm)/32
            padded = pcm + bytes(-len(pcm) % 1280)
            details[key].update(duration_ms=end, sha256=sha256(padded).hexdigest())
            results[key] = (padded, end, end)
    write(output/'sound.json', details)
    check(results.keys() == suite.TASKS.keys(), 'No qualifying audio')
    return results, details


def render(voice):
    if not (sys.flags.isolated and sys.dont_write_bytecode and Path(sys.executable).resolve() == DEV):
        raise RuntimeError('Development voice child only')
    name, model, config = VOICES[voice]
    path = ROOT/'.local'/name
    if (sha256(path.read_bytes()).hexdigest() != model
            or sha256(path.with_suffix('.onnx.json').read_bytes()).hexdigest() != config):
        raise RuntimeError('Changed voice')
    import audioop
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig
    ort.set_seed(728141)
    engine = PiperVoice.load(path)
    results = {}
    for key, words, base in json.loads(sys.stdin.buffer.read()):
        attempts = []
        encoded = None
        for n in range(24):
            scale = max(.80, round(base - (n % 8)*.02, 3))
            chunks = list(engine.synthesize(words, SynthesisConfig(length_scale=scale)))
            wave = b''.join(chunk.audio_int16_bytes for chunk in chunks)
            pcm = audioop.ratecv(wave, 2, 1, engine.config.sample_rate, 16000, None)[0]
            active = [audioop.rms(pcm[i:i+320], 2)>100 for i in range(0, len(pcm), 320)]
            start, end = active.index(True), len(active)-active[::-1].index(True)
            longest = value = 0
            for flag in active[start:end]:
                value = 0 if flag else value+10
                longest = max(longest, value)
            clip = pcm[start*320:end*320]
            attempts.append(dict(chunks=len(chunks), internal_ms=longest,
                                 scale=scale, sha256=sha256(clip).hexdigest()))
            if len(chunks) == 1 and longest <= 300:
                encoded = b64encode(clip).decode()
                break
        results[key] = encoded, attempts
    sys.stdout.buffer.write(json.dumps(results).encode())


if __name__ == '__main__' and sys.argv[1:2] == ['--render']:
    render(sys.argv[2])
