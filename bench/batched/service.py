"""Isolated Windows inference child. No controller, desktop, network or execution imports."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from abi import BATCH, WINDOW, verify, require
from decode import Decoder, Request, shared
from lookahead import FirstPiece

LIMIT = 262144


def put(stream, value):
    packet = json.dumps(value, separators=(',', ':'), ensure_ascii=True).encode('ascii')+b'\n'
    require(len(packet) <= LIMIT, 'Oversized test packet')
    stream.write(packet)
    stream.flush()


def get(stream):
    packet = stream.readline(LIMIT+1)
    require(packet.endswith(b'\n') and len(packet) <= LIMIT, 'Trial pipe closed or input too long')
    return json.loads(packet)


def prefill(decoder, slot, tokens, current, stats):
    """Warm the catalog, or chunk a prompt too long for one physical call."""
    backend = decoder.backend
    old = decoder.prompts.get(slot, [])
    keep = shared(old, tokens)
    if len(old) > keep:
        backend.trim(slot, keep)
    decoder.prompts[slot] = tokens[:keep]
    for start in range(keep, len(tokens), BATCH):
        if not current():
            raise InterruptedError
        end = min(start+BATCH, len(tokens))
        backend.process([(slot, i, tokens[i], i+1 == end) for i in range(start, end)])
        decoder.prompts[slot] = tokens[:end]
        stats['warm_tokens'] += end-start
    if not current():
        raise InterruptedError


def serve(decoder, request, current, stream, stats):
    if request['cmd'] == 'reset':
        decoder.reset({int(k): v for k,v in request['public'].items()})
        return True
    if request['cmd'] == 'prepare':
        clean = request['text'].replace('<|', '‹|').replace('|>', '|›')
        tokens = decoder.backend.tokens(decoder.head+clean)
        prefill(decoder, 1, tokens, current, stats)
        return True
    require(request['cmd'] == 'ask', 'Unexpected request')
    q = Request(**request['query'])
    require(q.slot in range(5) and q.grammar and 1 <= q.limit <= 512, 'Expected a bounded grammar')
    if q.slot >= 3:
        require(q.prompt.startswith(decoder.checks[q.slot]), 'Unexpected check prefix')
    # Grammar-only answers can contain Russian characters split across pieces.
    tokens = decoder.backend.tokens(decoder.render(q))
    require(len(tokens)+q.limit <= WINDOW, 'Context overflow')
    if len(tokens) > BATCH:
        prefill(decoder, q.slot, tokens[:-BATCH], current, stats)
    text = decoder.run([q], False, current, lambda _, piece: stream(piece),
                       lambda *_: None, stats)[q.slot]
    decoder.drafts.clear()
    return text.strip()


def worker(reader, writer):
    require(sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode, 'Use -I -B -X utf8')
    config = get(reader)
    require(config.get('cmd') == 'begin', 'Start via source.py only')
    verify()
    from native import open_native
    with open_native(True) as backend:
        active, total = backend.placement.get('layers', (0, 0))
        require(active == total and active > 0, 'Incomplete Vulkan placement')
        require(backend.tokens(config['test']) == config['ids'], 'Tokenizer mismatch')
        if config['bias']:
            backend.configure_bias(*config['bias'])
        first = FirstPiece(config['grammar'], config['names'], config['one'])
        decoder = Decoder(backend, config['head'], config['tail'], first)
        decoder.checks = {int(k): v for k,v in config['checks'].items()}
        require(set(decoder.checks) == {3, 4}, 'Expected five public contexts')
        put(writer, ['ready', backend.placement])

        def current():
            put(writer, ['valid', None])
            return get(reader) is True

        def stream(piece):
            put(writer, ['piece', piece])
            if get(reader) is not True:
                raise InterruptedError

        while True:
            command = get(reader)
            if command['cmd'] == 'close':
                backend.clear()
                put(writer, ['closed', dict(accepted=backend.accepted, fallback=backend.fallback)])
                break
            stats = Counter()
            try:
                reply = serve(decoder, command, current, stream, stats)
                put(writer, ['done', reply, stats])
            except InterruptedError:
                decoder.drafts.clear()
                put(writer, ['cancelled', None, stats])


if __name__ == '__main__':
    require(sys.argv[1:] == ['--worker'], 'Expected isolated worker')
    worker(sys.stdin.buffer, sys.stdout.buffer)
