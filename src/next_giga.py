"""GigaAM-v4 CPU backend. Load the Torch stack only in this private worker."""
from pathlib import Path
import os
import sys
import time
import hashlib
import json
import struct
import subprocess
import threading

LOCAL = Path(__file__).resolve().parents[1] / '.local'
ASSETS = LOCAL / 'next-giga'
SOURCE = 'dc0b2b56e98c55dddcce2ec6400ea8df3958883a700c153a869577bcf4f52db8'


def load():
    os.environ.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                      TRANSFORMERS_OFFLINE='1', USE_TF='0')
    if hashlib.sha256((ASSETS / 'modeling_gigaam.py').read_bytes()).hexdigest() != SOURCE:
        raise RuntimeError('Unexpected GigaAM implementation')
    sys.path[:0] = [str(ASSETS/'packages'), str(LOCAL/'lab'), str(ASSETS)]
    import torch
    torch.set_num_threads(4)
    from modeling_gigaam import GigaAMDualASR, omegaconf
    from safetensors.torch import load_file
    cfg = omegaconf.OmegaConf.create(json.loads((ASSETS/'config.json').read_text())['cfg'])
    for item in cfg.decodings.values():
        item.model_path = str(ASSETS / Path(item.model_path).name)
    model = GigaAMDualASR(cfg)
    params = load_file(str(ASSETS/'model.safetensors'), device='cpu')
    model.load_state_dict({k.removeprefix('model.'): v for k,v in params.items()})
    return model.eval()


class Decoder:
    def __init__(self, model, context=160):
        from modeling_gigaam import GigaAMStreaming
        self.stream = GigaAMStreaming(model, context)
        self.text = ''

    def feed(self, pcm):
        import torch
        samples = torch.frombuffer(bytearray(pcm), dtype=torch.int16).float()/32768
        self.text += self.stream.transcribe_partial(samples)['raw'].text
        return self.text

    def finish(self):
        self.text += self.stream.flush()['raw'].text
        return self.text


def benchmark():
    from next_clips import clip, phrase
    stimuli = [(name,clip(name)) for name in ('linked','paused','alternate','negative','replace','digest')]
    stimuli.append(('mixed', phrase('Открой настройки Bluetooth и подключи Pixel Buds')))
    start = time.perf_counter()
    model = load()
    print('load_ms',round((time.perf_counter()-start)*1000), 'device',next(model.parameters()).device, flush=True)
    for name, pcm in stimuli:
        decoder = Decoder(model)
        first_tab = None
        start = time.perf_counter()
        for i in range(0,len(pcm),1280):
            words = decoder.feed(pcm[i:i+1280])
            if not first_tab and 'вкладку' in words:
                first_tab = min(len(pcm), i+1280)//32
        text = decoder.finish()
        elapsed = (time.perf_counter()-start)*1000
        print(name, 'audio_ms',len(pcm)//32, 'compute_ms',round(elapsed),
              'first_tab_audio_ms', first_tab, text, flush=True)


def serve():
    # No HTTP, downloads or sockets are needed. Do not retain a stream
    # between gestures, including a cancel during a decoder call.
    def offline(event, args):
        if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
            raise OSError('Speech worker is local only')
    sys.addaudithook(offline)
    model = load()
    decoder = None
    print('ready', flush=True)
    while header := sys.stdin.buffer.read(4):
        size, = struct.unpack('<i', header)
        if size == -1:
            decoder = None
            print('reset', flush=True)
        elif size == 0:
            print(decoder.finish() if decoder else '', flush=True)
            decoder = None
        elif 0 < size <= 1280 and size % 2 == 0:
            if decoder is None:
                decoder = Decoder(model)
            print(decoder.feed(sys.stdin.buffer.read(size)), flush=True)
        else:
            raise ValueError('Invalid audio packet')


class Worker:
    def __init__(self):
        self.lock = threading.Lock()
        self.proc = subprocess.Popen(
            [str(LOCAL/'py/python.exe'), '-X', 'utf8', str(Path(__file__).resolve()), '--worker'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        timer = threading.Timer(35, self.close)
        timer.start()
        try:
            if self.proc.stdout.readline().strip() != b'ready':
                raise RuntimeError('Speech model unavailable')
        except BaseException:
            self.close()
            raise
        finally:
            timer.cancel()

    def exchange(self, size, data=b''):
        self.proc.stdin.write(struct.pack('<i', size) + data)
        self.proc.stdin.flush()
        reply = self.proc.stdout.readline(8192)
        if not reply.endswith(b'\n'):
            raise RuntimeError('Speech engine stopped')
        return reply.decode('utf-8').strip()

    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait()


class Stream:
    def __init__(self, worker):
        self.worker = worker

    def feed(self, pcm):
        return self.worker.exchange(len(pcm), pcm) if pcm else self.worker.exchange(0)


if __name__ == '__main__':
    if sys.argv[1:] == ['--worker']:
        serve()
    else:
        benchmark()
