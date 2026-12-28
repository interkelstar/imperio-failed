"""Generate only the fixed synthetic stimuli in the development environment."""
import audioop
from base64 import b64encode
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from cases import CASES


def build_audio():
    """Keep the original synthesis order, even when requesting a subset."""
    import onnxruntime as ort
    from piper import PiperVoice
    from piper.config import SynthesisConfig

    ort.set_seed(8031)
    voice = PiperVoice.load(str(ROOT / '.local' / 'voice.onnx'))
    packets = {}
    for case in CASES:
        clips = []
        for phrase in case.phrase:
            samples = b''.join(x.audio_int16_bytes for x in voice.synthesize(
                               phrase, SynthesisConfig(length_scale=case.speed)))
            pcm = audioop.ratecv(samples, 2, 1, voice.config.sample_rate, 16000, None)[0]
            voiced = [i for i in range(0, len(pcm), 320) if audioop.rms(pcm[i:i+320], 2) > 100]
            clips.append(pcm[voiced[0]:voiced[-1]+320])
        speech = bytes(32*case.gap).join(clips)
        packets[case.key] = (speech + bytes(-len(speech)%1280), len(clips[0])/32, len(speech)/32)
    return packets


if __name__ == '__main__':
    data = {key: (b64encode(audio).decode('ascii'), first, end)
            for key, (audio, first, end) in build_audio().items()}
    sys.stdout.buffer.write(json.dumps(data).encode('ascii'))
