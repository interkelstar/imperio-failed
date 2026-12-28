"""Inert framing, UTF-8, revocation and KV checks for the PCM transport adapter."""
from collections import Counter
from io import BytesIO
from threading import Lock

from abi import require
from bridge import Serial, attribution_setup
from checks import Table, run_tests
from decode import Decoder
from lookahead import FirstPiece
from service import get, put, serve
from study import api


def check():
    run_tests()
    stream = BytesIO()
    put(stream, ['piece', 'данные'])
    stream.seek(0)
    require(get(stream) == ['piece', 'данные'], 'Broken framing')
    sim = Table()
    sim.piece = lambda value: bytes([value]) if value else None
    sim.script = {0: 'нет'.encode('utf-8').decode('latin1')}
    decoder = Decoder(sim, '^', '$')
    current = lambda: True
    stats = Counter()
    chunks = []
    serve(decoder, dict(cmd='reset', public={'0':'policy','2':'secondary'}), current,
          chunks.append, stats)
    serve(decoder, dict(cmd='prepare', text='labels'), current, chunks.append, stats)
    require(decoder.prompts[1] == sim.tokens('^labels'), 'Catalog prefill mixed into speech')
    result = serve(decoder, dict(cmd='ask', query=dict(slot=0, prompt='a'*2350, grammar='table',
                                                       limit=8)), current, chunks.append, stats)
    require(result == 'нет' and ''.join(chunks) == result, 'Incorrect byte-piece conversion')
    require(sim.cache[0] == sim.tokens('^'+'a'*2350+'$'), 'Incorrect long prompt cache')
    require(sim.cache[1] == sim.tokens('^labels'), 'Corrupted catalog cache')

    sim.script = {0: 'SelectTab"]', 2: 'A', 4: 'HERE'}
    decoder.first = FirstPiece(api.BROWSER_RULE, api.BROWSER_TOOLS, True)
    decoder.checks = {3: api.AFTER_VISIT, 4: api.SCROLL_SOURCE}
    for i, words in enumerate(('one', 'one two')):
        request = dict(slot=0, prompt=f'Speech: "{words}"', prefix='["',
                       grammar=api.BROWSER_RULE, limit=84)
        cost = Counter()
        answer = serve(decoder, dict(cmd='ask', query=request), current, chunks.append, cost)
        require(answer == '["SelectTab"]' and cost['second_row'] == i, 'Lost first observation')
        check = dict(slot=4, prompt=api.SCROLL_SOURCE+words, grammar='table', limit=6)
        require(serve(decoder, dict(cmd='ask', query=check), current, chunks.append, Counter()) == 'HERE',
                'Missing source context')
    if hasattr(api, 'attribution_conflict'):
        class PolicyServer:
            def _receive(self, body):
                return 'A'

            def ask(self, prompt, limit, **kwargs):
                require(kwargs['attribution'] and limit == 1, 'Missing attribution')
                return self._receive({'logit_bias': [['A', 2.]]})

            def _post(self, method, url, params):
                require(url == '/tokenize' and not params['add_special'], 'Bad bias tokenization')
                return dict(tokens=[65])

        require(attribution_setup(PolicyServer(), api) == ((2., 65), [False, False]),
                'Unexpected attribution policy')

    trial = Serial.__new__(Serial)
    trial.lease, trial.guard = Lock(), Lock()
    trial.closed = False
    trial.epoch = trial.demand = 0
    trial.calls = []
    sent = []
    trial.send = sent.append
    records = iter([['valid', None], ['piece', 'A'], ['cancelled', None, {}],
                    ['valid', None], ['piece', 'B'], ['done', 'B', {}],
                    ['valid', None], ['piece', 'C'], ['cancelled', None, {}]])
    trial.receive = lambda: next(records)

    def obsolete(piece):
        raise InterruptedError

    try:
        trial.ask('synthetic', grammar='table', on_token=obsolete)
    except InterruptedError:
        pass
    require(sent[1:] == [True, False] and trial.calls[-1]['state'] == 'cancelled',
            'First cancellation was lost')
    require(trial.ask('replacement', grammar='table') == 'B', 'Reply boundary was lost')
    try:
        trial.ask('revoked', grammar='table', on_token=lambda _: trial.cancel())
    except InterruptedError:
        pass
    require(sent[-1] is False and trial.calls[-1]['state'] == 'cancelled' and not trial.demand
            and not trial.lease.locked(), 'Cancelled callback or lease leak')
    trial.demand = 1
    require(trial.prepare('labels') is False, 'Preparation preempted speech')
