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
# Transport failure limit after startup. Audio ingress keeps its own 850 ms budget.
DESKTOP_EXCHANGE_TIMEOUT = 2.5
# Only the active desktop decoder can retain a short utterance for
# bidirectional final recognition. Never spill samples to a file.
FINAL_CONTEXT_BYTES = 10*32000
RIGHT_CONTEXT_PACKETS = 4
REDECODE = -2


def load(*, desktop=False):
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
    if desktop:
        return _desktop_model(cfg, load_file)
    model = GigaAMDualASR(cfg)
    params = load_file(str(ASSETS/'model.safetensors'), device='cpu')
    model.load_state_dict({k.removeprefix('model.'): v for k,v in params.items()})
    return model.eval()


def _desktop_model(cfg, load_file):
    """Pack one dense matrix at a time in the private CPU speech process."""
    import torch
    import modeling_gigaam as mg
    from torch.ao.nn.quantized.dynamic import Linear
    from torch.ao.quantization import quantize_dynamic

    # The pinned configuration resolves this constructor by name in
    # modeling_gigaam. Only build shapes for the encoder. The audio front
    # end initializes real CPU buffers and must never use a meta device.
    encoder = mg.ZapformerEncoder

    def skeleton(*args, **kwargs):
        with torch.device('meta'):
            return encoder(*args, **kwargs)

    mg.ZapformerEncoder = skeleton
    try:
        model = mg.GigaAMDualASR(cfg)
    finally:
        mg.ZapformerEncoder = encoder
    if not all(p.is_meta for p in model.encoder.parameters()):
        raise RuntimeError('Unexpected speech encoder layout')
    params = load_file(str(ASSETS/'model.safetensors'), device='cpu')
    # The full-precision heads and buffers outlive packing. Own their
    # storage so they cannot keep the entire source mapping resident.
    model.load_state_dict({k.removeprefix('model.'): v.clone() if v.dtype == torch.float32 else v
                           for k,v in params.items()}, strict=True, assign=True)
    del params
    if any(t.is_meta for t in (*model.parameters(), *model.buffers())):
        raise RuntimeError('Incomplete speech weights')
    model.eval()
    torch.set_num_threads(2)
    active = torch.nn.ModuleList([model.encoder, model.heads['e2e']]).eval()
    names = [name for name, layer in active.named_modules() if type(layer) is torch.nn.Linear]
    if not names:
        raise RuntimeError('Missing speech layers')
    work = torch.empty(max(active.get_submodule(k).weight.numel() for k in names), dtype=torch.float32)
    for name in names:
        layer = active.get_submodule(name)
        matrix = work[:layer.weight.numel()].view(layer.weight.shape)
        matrix.copy_(layer.weight.detach())
        layer.weight = torch.nn.Parameter(matrix, requires_grad=layer.weight.requires_grad)
        # A packed operator may retain the bias. It must not alias work.
        if layer.bias is not None:
            layer.bias = torch.nn.Parameter(layer.bias.detach().float(), requires_grad=layer.bias.requires_grad)
        piece = torch.nn.ModuleList([layer]).eval()
        quantize_dynamic(piece, {torch.nn.Linear}, dtype=torch.qint8, inplace=True)
        active.set_submodule(name, piece[0])
        del piece, layer
    del matrix, work
    model.encoder.float()
    if (names != [k for k,m in active.named_modules() if isinstance(m, Linear)]
            or any(t.device.type != 'cpu' or t.is_floating_point() and t.dtype != torch.float32
                   for t in (*model.parameters(), *model.buffers()))):
        raise RuntimeError('Speech model conversion incomplete')
    return model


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


class DesktopDecoder(Decoder):
    """Keep live subwords, plus progress on the pinned RNN-T frame grid."""
    def __init__(self, model):
        super().__init__(model, 160, punctuated=True)
        self._seen = self._lexical = self._complete = 0
        self._window = bytearray()

    def feed(self, pcm):
        if self._window is not None:
            if len(self._window)+len(pcm) <= FINAL_CONTEXT_BYTES+1280*RIGHT_CONTEXT_PACKETS:
                self._window.extend(pcm)
            else:
                self._window = None
        return super().feed(pcm)

    def rescore(self):
        """One sealed, uninterrupted request. Exclude all acoustic padding."""
        import torch
        padding = 1280*RIGHT_CONTEXT_PACKETS
        buf, self._window = self._window, None
        if buf is None or len(buf) <= padding or any(buf[-padding:]):
            raise RuntimeError('Invalid final speech window')
        del buf[-padding:]
        model = self.stream.model
        with torch.inference_mode():
            waveform = torch.frombuffer(buf,dtype=torch.int16).float().unsqueeze(0)/32768
            lengths = torch.tensor([waveform.shape[-1]])
            encoded, sizes = model(waveform, lengths, future_context_ms=None)
            text = model._decode_head(model.heads[self.head], model.decodings[self.head],
                                      encoded, sizes)[0][0]
            return text.strip()

    def markers(self, final=False):
        state = self.stream.decoder_states[self.head]
        tokenizer = self.stream.model.decodings[self.head].tokenizer
        if not self._seen <= len(state.tokens) == len(state.frames):
            raise RuntimeError('Invalid speech alignment')
        # Identical word boundaries to GigaAMStreaming._publish in its timed
        # mode. That mode also withholds the partial word, which we still need
        # for interrupting stale work. Only inspect new token IDs here.
        boundary = None
        for i in range(self._seen, len(state.tokens)):
            token = state.tokens[i]
            piece = tokenizer.id_to_str(token)
            if piece == ' ' or piece.startswith('▁'):
                boundary = i+1 if piece == ' ' else i
            # Punctuation or a space on a late frame must not make old
            # words look like a response to a new acoustic onset.
            if any(c.isalnum() for c in tokenizer.decode([token])):
                end = (state.frames[i]+1)*self.stream._frame_ms*self.stream.sample_rate/1000
                self._lexical = min(self.stream._samples, round(end))
        self._seen = len(state.tokens)
        text = self.text.strip()
        if final:
            self._complete = len(text)
        elif boundary:
            prefix = tokenizer.decode(state.tokens[:boundary]).strip()
            self._complete = len(prefix) if text.startswith(prefix) else 0
        return self._lexical, self._complete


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
    if desktop:
        # This private process imports NumPy through Torch. Reserve a
        # single BLAS worker independently of Torch's inference threads.
        os.environ['OPENBLAS_NUM_THREADS'] = '1'
    model = load(desktop=desktop)
    if desktop:
        from desk_encoder import configured
        with configured(model):
            return _serve(model, desktop)
    return _serve(model, desktop)


def _serve(model, desktop):
    def stream():
        return DesktopDecoder(model) if desktop else Decoder(model)
    warm = stream()
    for _ in range(12):
        warm.feed(bytes(1280))
    warm.finish()
    del warm
    decoder = None
    print('ready', flush=True)
    while header := sys.stdin.buffer.read(4):
        size, = struct.unpack('<i', header)
        if (size < -1 and not (desktop and size == REDECODE and decoder is not None)
                or size > 1280 or size > 0 and size % 2):
            raise ValueError('Invalid audio packet')
        pcm = sys.stdin.buffer.read(size) if size > 0 else None
        if size > 0 and len(pcm) != size:
            return
        started = time.perf_counter_ns()
        if size == -1:
            decoder = None
            text = 'reset'
        elif size in (0, REDECODE):
            text = decoder.finish() if decoder else ''
        else:
            if decoder is None:
                decoder = stream()
            text = decoder.feed(pcm)
        markers = ()
        if desktop:
            markers = decoder.markers(final=size in (0, REDECODE)) if decoder else (0, 0)
            if size == REDECODE:
                markers = (*markers, decoder.rescore())
        if size in (0, REDECODE):
            decoder = None
        elapsed = time.perf_counter_ns() - started
        print(json.dumps((elapsed, text, *markers), ensure_ascii=False), flush=True)
        del pcm, text, markers


class Worker:
    _clock = _monitor = None

    def __init__(self, *, cancelled=None, desktop=False):
        from next_child import keep_child_local

        self.lock = threading.Lock()
        self.owner = None
        self.desktop = desktop
        self.job = None
        self.stopping = False
        if desktop and cancelled and cancelled():
            raise InterruptedError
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
            if desktop:
                self._clock = threading.Condition()
                self._deadline = None
                self._timed_out = False
                monitor = threading.Thread(target=self._watch_exchange, name='Speech exchange', daemon=True)
                monitor.start()
                self._monitor = monitor
        except BaseException:
            self.close()
            raise

    def _watch_exchange(self):
        # Sleep indefinitely between requests. Never acquire the pipe owner's
        # transport lock, even while terminating an unresponsive reader.
        with self._clock:
            while not self.stopping:
                if self._deadline is None:
                    self._clock.wait()
                elif (left := self._deadline - time.monotonic()) > 0:
                    self._clock.wait(left)
                else:
                    self._timed_out = self.stopping = True
                    self._terminate()

    def _arm(self):
        with self._clock:
            if self.stopping or self._deadline is not None:
                raise RuntimeError('Speech engine unavailable')
            self._deadline = time.monotonic() + DESKTOP_EXCHANGE_TIMEOUT
            self._clock.notify()

    def _disarm(self):
        with self._clock:
            # The reader can win the scheduling race after the deadline.
            # Never publish a late reply or let this timer affect a new gesture.
            if not self.stopping and time.monotonic() >= self._deadline:
                self._timed_out = self.stopping = True
                self._terminate()
            self._deadline = None
            self._clock.notify()
            if self._timed_out:
                raise TimeoutError('Speech worker did not respond')

    def exchange(self, size, data=b'', *, lock_ns=0, report=None):
        started = time.perf_counter_ns()
        if self._clock is not None:
            self._arm()
        try:
            self.proc.stdin.write(struct.pack('<i', size) + data)
            self.proc.stdin.flush()
            reply = self.proc.stdout.readline(16384)
        finally:
            if self._clock is not None:
                self._disarm()
        if not reply.endswith(b'\n'):
            raise RuntimeError('Speech engine stopped')
        response = json.loads(reply)
        compute_ns, text, *markers = response
        if len(markers) != (2 + int(size == REDECODE) if self.desktop else 0):
            raise RuntimeError('Invalid speech response')
        if report is not None:
            wall_ns = time.perf_counter_ns() - started
            report('decoder', dict(kind='feed' if size > 0 else 'reset' if size == -1 else 'finish',
                                   giga_ms=compute_ns/1e6, ipc_ms=max(0, wall_ns-compute_ns)/1e6,
                                   lock_ms=lock_ns/1e6))
        return (text.strip(), *markers) if self.desktop else text.strip()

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
        if self._clock is not None:
            with self._clock:
                self.stopping = True
                self._clock.notify()
                self._terminate()
            return
        self.stopping = True
        self._terminate()

    def _terminate(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait()

    def close(self):
        # Stop first so a pending exchange can leave the transport lock.
        try:
            self.interrupt()
        finally:
            if self._monitor is not None:
                self._monitor.join()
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
        self.lexical_samples = self.complete_chars = None
        self.refinement = None
        self.padding_text = ()
        self._samples = 0

    def _accept(self, size, reply):
        if not self.worker.desktop:
            return reply
        text, lexical, complete, *other = reply
        samples = 0 if size == -1 else self._samples + max(size,0)//2
        if (type(lexical) is not int or type(complete) is not int
                or not 0 <= lexical <= samples or not 0 <= complete <= len(text)
                or size == -1 and (lexical or complete)
                or size in (0, REDECODE) and complete != len(text)
                or size != -1 and lexical < (self.lexical_samples or 0)
                or len(other) != int(size == REDECODE)
                or other and not isinstance(other[0], str)):
            raise RuntimeError('Invalid speech markers')
        self._samples = samples
        self.refinement = other[0] if other else None
        self.lexical_samples, self.complete_chars = lexical, complete
        return text

    def request(self, size, data=b''):
        if self.token is None:
            return self._accept(size, self.worker.exchange(size, data))
        started = time.perf_counter_ns()
        with self.worker.lock:
            if self.done.is_set():
                raise InterruptedError('Capture cancelled')
            if size == -1:
                self.worker.owner = self.token
            elif self.worker.owner is not self.token:
                raise InterruptedError('Superseded audio stream')
            reply = self.worker.exchange(size, data, lock_ns=time.perf_counter_ns()-started,
                                         report=self.report)
            if size in (0, REDECODE):
                self.worker.owner = None
            if self.done.is_set():
                raise InterruptedError('Late decoder result')
            return self._accept(size, reply)

    def feed(self, pcm):
        return self.request(len(pcm), pcm) if pcm else self.request(0)

    def finish_window(self):
        """Complete the final acoustic window after release, never as live speech."""
        if not self.worker.desktop or not self._samples:
            return self.feed(None)
        end = self._samples
        # Feed the recognizer in the same packet size as the real capture.
        # No sleeping, reporting as incoming PCM, or publishing intermediate
        # hypotheses. Every exchange still checks ownership and cancellation.
        padding = tuple(self.feed(bytes(1280)) for _ in range(RIGHT_CONTEXT_PACKETS))
        final = self.request(REDECODE if 2*end <= FINAL_CONTEXT_BYTES else 0)
        self.padding_text = padding
        self._samples = end
        self.lexical_samples = min(end, self.lexical_samples)
        return final


if __name__ == '__main__':
    if sys.argv[1:] == ['--desktop']:
        serve(True)
    elif sys.argv[1:] == ['--worker']:
        serve()
    else:
        benchmark()
