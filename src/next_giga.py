"""GigaAM-v4 CPU backend. Load the Torch stack only in this private worker."""
from pathlib import Path
from contextlib import contextmanager
import errno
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
    def __init__(self, model, context=320, *, punctuated=False):
        from modeling_gigaam import GigaAMStreaming
        self.stream = GigaAMStreaming(model, context)
        # Decode only the requested head. Next keeps the historical raw
        # transcript. Desktop uses native punctuation and language casing.
        self.head = 'e2e' if punctuated else 'raw'
        self.stream._decoders.pop('raw' if punctuated else 'e2e', None)
        self.text = ''

    def feed(self, pcm):
        import torch
        samples = torch.frombuffer(bytearray(pcm), dtype=torch.int16).float()/32768
        self.text += self.stream.transcribe_partial(samples)[self.head].text
        return self.text

    def finish(self):
        self.text += self.stream.flush()[self.head].text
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


def serve(desktop=False):
    # No HTTP, downloads or sockets are needed. Do not retain a stream
    # between gestures, including a cancel during a decoder call.
    def offline(event, args):
        if event in ('socket.connect', 'socket.sendto', 'socket.getaddrinfo'):
            raise OSError('Speech worker is local only')
    sys.addaudithook(offline)
    model = load()
    if desktop:
        # The pinned CPU build supports dynamic INT8 for the linear layers
        # of the active recognizer. Other heads and historical Next stay
        # unchanged. Do all conversion here, before accepting any audio.
        import torch
        from torch.ao.nn.quantized.dynamic import Linear
        from torch.ao.quantization import quantize_dynamic
        active = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
        layers = {k for k, m in active.named_modules() if type(m) is torch.nn.Linear}
        quantize_dynamic(active, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
        if not layers or layers != {k for k, m in active.named_modules() if isinstance(m, Linear)}:
            raise RuntimeError('Speech model conversion incomplete')
    def stream():
        return Decoder(model, 160 if desktop else 320, punctuated=desktop)
    warm = stream()
    for _ in range(12):
        warm.feed(bytes(1280))
    warm.finish()
    del warm
    decoder = None
    print('ready', flush=True)
    while header := sys.stdin.buffer.read(4):
        size, = struct.unpack('<i', header)
        if size < -1 or size > 1280 or size > 0 and size % 2:
            raise ValueError('Invalid audio packet')
        pcm = sys.stdin.buffer.read(size) if size > 0 else None
        if size > 0 and len(pcm) != size:
            return
        started = time.perf_counter_ns()
        if size == -1:
            decoder = None
            text = 'reset'
        elif size == 0:
            text = decoder.finish() if decoder else ''
            decoder = None
        else:
            if decoder is None:
                decoder = stream()
            text = decoder.feed(pcm)
        elapsed = time.perf_counter_ns() - started
        print(json.dumps((elapsed, text), ensure_ascii=False), flush=True)
        del pcm, text


class Worker:
    def __init__(self, *, cancelled=None, desktop=False):
        from next_child import keep_child_local

        self.lock = threading.Lock()
        self.owner = None
        self.job = None
        self.stopping = False
        self.proc = subprocess.Popen(
            [str(LOCAL/'py/python.exe'), '-B', '-X', 'utf8', str(Path(__file__).resolve()),
             '--desktop' if desktop else '--worker'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            self.job = keep_child_local(self.proc)
            # Interrupt a blocked read, but leave pipe ownership to the reader.
            initialized = threading.Event()
            def watchdog():
                deadline = time.monotonic() + 35
                while not initialized.wait(.05):
                    if time.monotonic() >= deadline or (cancelled and cancelled()):
                        self.interrupt()
                        return
            timer = threading.Thread(target=watchdog, name='Speech startup')
            timer.start()
            try:
                ready = self.proc.stdout.readline().strip()
            finally:
                initialized.set()
                timer.join()
            if ready != b'ready' or self.proc.poll() is not None:
                raise RuntimeError('Speech model unavailable')
        except BaseException:
            self.close()
            raise

    def exchange(self, size, data=b'', *, lock_ns=0, report=None):
        started = time.perf_counter_ns()
        self.proc.stdin.write(struct.pack('<i', size) + data)
        self.proc.stdin.flush()
        reply = self.proc.stdout.readline(16384)
        if not reply.endswith(b'\n'):
            raise RuntimeError('Speech engine stopped')
        compute_ns, text = json.loads(reply)
        if report is not None:
            wall_ns = time.perf_counter_ns() - started
            report('decoder', dict(kind='feed' if size > 0 else 'reset' if size < 0 else 'finish',
                                   giga_ms=compute_ns/1e6, ipc_ms=max(0, wall_ns-compute_ns)/1e6,
                                   lock_ms=lock_ns/1e6))
        return text.strip()

    @contextmanager
    def decoding(self, done, report=None):
        """A new gesture can take the decoder after just one in-flight packet.

        Never hold the transport lock while waiting for audio or publishing
        text. A stale release must not flush or reset the new gesture.
        """
        token = object()

        def fresh():
            stream = Stream(self, token, done, report)
            stream.request(-1)
            return stream

        try:
            yield fresh
        finally:
            started = time.perf_counter_ns()
            with self.lock:
                if self.owner is token:
                    self.owner = None
                    if not self.stopping and self.proc.poll() is None:
                        self.exchange(-1, lock_ns=time.perf_counter_ns()-started, report=report)

    def interrupt(self):
        """Unblock pipe I/O without taking the lock held by its reader."""
        self.stopping = True
        if self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait()

    def close(self):
        # Stop first so a pending exchange can leave the transport lock.
        try:
            self.interrupt()
        finally:
            with self.lock:
                if self.job is not None:
                    self.job.Close()
                    self.job = None
                self.proc.stdout.close()
                try:
                    self.proc.stdin.close()
                except OSError as exc:
                    # Windows also reports EINVAL on a buffered write after EOF.
                    if exc.errno not in (errno.EPIPE, errno.EINVAL):
                        raise


class Stream:
    def __init__(self, worker, token=None, done=None, report=None):
        self.worker = worker
        self.token, self.done, self.report = token, done, report

    def request(self, size, data=b''):
        if self.token is None:
            return self.worker.exchange(size, data)
        started = time.perf_counter_ns()
        with self.worker.lock:
            if self.done.is_set():
                raise InterruptedError('Capture cancelled')
            if size < 0:
                self.worker.owner = self.token
            elif self.worker.owner is not self.token:
                raise InterruptedError('Superseded audio stream')
            text = self.worker.exchange(size, data, lock_ns=time.perf_counter_ns()-started,
                                        report=self.report)
            if size == 0:
                self.worker.owner = None
            if self.done.is_set():
                raise InterruptedError('Late decoder result')
            return text

    def feed(self, pcm):
        return self.request(len(pcm), pcm) if pcm else self.request(0)


if __name__ == '__main__':
    if sys.argv[1:] == ['--desktop']:
        serve(True)
    elif sys.argv[1:] == ['--worker']:
        serve()
    else:
        benchmark()
