"""Compare streaming heads on unmodified generated speech, no recording."""
import subprocess
from pathlib import Path
import tempfile
import sys
import time

from next_giga import load

SAMPLES = (
    'Пролистай поближе к концу, а потом вернись, откуда начали.',
    'Мне, наверное, лучше третью вкладку. Ой, нет, четвёртую.',
    'Покажи табличку с часами работы и опустись в самый низ.',
    'Не открывай сейчас ничего, это был просто пример.',
    'Где можно настроить Bluetooth? Перейди туда.',
    'Сверни это и открой мне окно Проводника.',
    'Мне нужна соседняя страница справа. Посмотри, что в её конце, и вернись сюда.',
)


def check(pcm):
    import torch
    from modeling_gigaam import GigaAMStreaming
    for context in GigaAMStreaming(model).supported_future_context_ms:
        stream = GigaAMStreaming(model, context)
        heads = list(stream._decoders)
        result = {head: '' for head in heads}
        timeline = []
        peak = 0
        start = time.perf_counter()
        for i in range(0, len(pcm)+1280, 1280):
            t = time.perf_counter()
            chunk = pcm[i:i+1280]
            update = (stream.transcribe_partial(torch.frombuffer(bytearray(chunk), dtype=torch.int16).float()/32768)
                      if chunk else stream.flush())
            peak = max(peak, time.perf_counter()-t)
            if any(part.text for part in update.values()):
                timeline.append((i//32, *(update[h].text for h in heads)))
            for h in heads:
                result[h] += update[h].text
        print(context, round(1000*(time.perf_counter()-start)), round(peak*1000), result, flush=True)
        if context == 320:
            print(timeline, flush=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='ImperioVoice-') as name:
        if len(sys.argv)>1:
            from next_clips import phrase
            for i, words in enumerate(SAMPLES):
                (Path(sys.argv[1])/f'{i}.pcm').write_bytes(phrase(words))
        else:
            subprocess.run([sys.executable, '-B', '-X', 'utf8', __file__, name], check=True)
            model = load()
            for item in Path(name).glob('*.pcm'):
                print(item.name)
                check(item.read_bytes())
