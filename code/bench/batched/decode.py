"""Causal verification of previous token IDs, independent of any speech or UI semantics."""
import codecs
from contextlib import ExitStack
from dataclasses import dataclass
from time import perf_counter_ns

from abi import BATCH, WINDOW, require


@dataclass(frozen=True)
class Request:
    slot: int
    prompt: str
    grammar: str
    limit: int
    prefix: str = ''
    attribution: bool = False


@dataclass
class Lane:
    request: Request
    prompt: list
    pending: list
    keep: int
    sampler: object
    draft: list
    sampled: list
    text: str = ''
    finished: bool = False


def shared(old, new):
    # Always rescore the last input token. Even a strict shortening can
    # produce a new answer and calls for a fresh grammar.
    at = 0
    while at < min(len(old), len(new)-1) and old[at] == new[at]:
        at += 1
    return at


class Decoder:
    def __init__(self, backend, head, tail, first=None):
        self.backend = backend
        self.head, self.tail = head, tail
        self.prompts, self.drafts = {}, {}
        self.first = first

    def reset(self, public):
        self.backend.clear()
        if self.first:
            self.first.clear()
        self.drafts.clear()
        self.prompts.clear()
        for seq, instruction in public.items():
            tokens = self.backend.tokens(self.head + instruction)
            # Equal public instruction prefixes, with no synthetic answer
            # or private text carried across episode boundaries.
            self.backend.process([(seq, i, t, i == len(tokens)-1) for i, t in enumerate(tokens)])
            self.prompts[seq] = tokens

    def render(self, req):
        clean = req.prompt.replace('<|', '‹|').replace('|>', '|›')
        return self.head + clean + self.tail + req.prefix

    def run(self, requests, use_draft, current, on_token, on_done, stats):
        backend = self.backend
        require(requests and len({q.slot for q in requests}) == len(requests), 'Duplicate sequence')

        def check():
            if not current():
                raise InterruptedError

        with ExitStack() as stack:
            lanes = {}
            decoders = {}
            check()
            for q in requests:
                slot = q.slot
                if q.attribution:
                    require(slot == 2 and q.limit == 1 and not q.prefix
                            and q.grammar == 'root ::= "A" | "B"' and not use_draft,
                            'Only the terminal attribution logit may be biased')
                prompt = backend.tokens(self.render(q))
                require(len(prompt)+q.limit <= WINDOW, 'Context overflow')
                keep = shared(self.prompts.get(slot, []), prompt)
                draft = self.drafts.get(slot, [])[:min(6, q.limit-1)] if use_draft else []
                if self.first:
                    require(not use_draft and len(requests) == 1, 'Mixed proposal policies')
                    draft = self.first.begin(q, len(prompt)-keep < BATCH, stats)
                sampler = stack.enter_context(backend.sampler(q.grammar))
                lanes[slot] = Lane(q, prompt, prompt[keep:], keep, sampler, draft, [])
                decoders[slot] = codecs.getincrementaldecoder('utf-8')()
                stats['cached'] += keep
                stats['prefill'] += len(prompt)-keep
            check()
            for slot, lane in lanes.items():
                if len(self.prompts.get(slot, [])) > lane.keep:
                    backend.trim(slot, lane.keep)
                self.prompts[slot] = lane.prompt[:lane.keep]
            lengths = {slot: lane.keep for slot, lane in lanes.items()}
            try:
                while any(not lane.finished for lane in lanes.values()):
                    check()
                    entries, rows = [], {}
                    for slot, lane in lanes.items():
                        if lane.finished:
                            continue
                        first = len(entries) + len(lane.pending)-1
                        rows[slot] = range(first, first+len(lane.draft)+1)
                        for i, token in enumerate(lane.pending + lane.draft):
                            entries.append((slot, lane.keep+i, token, len(entries) >= first))
                        stats['proposed'] += len(lane.draft)
                    submitted = perf_counter_ns()
                    backend.process(entries)
                    elapsed = perf_counter_ns() - submitted
                    stats['process_us'] += elapsed//1000
                    if not stats['batches']:
                        stats['first_batch_us'] = elapsed//1000
                        stats['first_width'] = len(rows)
                        stats['first_tokens'] = len(entries)
                    stats['batches'] += 1
                    for slot in rows:
                        lane = lanes[slot]
                        lengths[slot] = lane.keep + len(lane.pending) + len(lane.draft)
                        self.prompts[slot] = lane.prompt
                    check()
                    for slot, indices in rows.items():
                        lane = lanes[slot]
                        for step, index in enumerate(indices):
                            # The logits for the final prompt token predict draft[0].
                            # A later position may be used iff *all* its parents won.
                            check()
                            started = perf_counter_ns()
                            token = backend.sample(lane.sampler, index)
                            if lane.request.attribution:
                                token = backend.attributed(index, token)
                            piece = backend.piece(token)
                            stats['sample_us'] += (perf_counter_ns()-started)//1000
                            check()
                            if self.first and not lane.sampled:
                                self.first.observe(lane.request, token, piece, stats)
                            if step == 1 and self.first:
                                stats['second_row'] += 1
                            if piece is not None:
                                if isinstance(piece, bytes):
                                    piece = decoders[slot].decode(piece)
                                if not lane.sampled:
                                    piece = lane.request.prefix + piece
                                lane.sampled.append(token)
                                lane.text += piece
                                if piece:
                                    on_token(slot, piece)
                            if piece is None or len(lane.sampled) == lane.request.limit:
                                decoders[slot].decode(b'', final=True)
                                lane.finished = True
                                on_done(slot, lane.text)
                                break
                            if step < len(lane.draft) and token == lane.draft[step]:
                                stats['accepted'] += 1
                                continue
                            # First mismatch, or another token beyond the draft.
                            # Only this newly sampled token goes back through the model.
                            stats['mismatch'] += int(step < len(lane.draft))
                            lane.keep += len(lane.pending) + step
                            lane.pending, lane.draft = [token], []
                            break
                    for slot in rows:
                        lane = lanes[slot]
                        if not lane.finished and lengths[slot] > lane.keep:
                            backend.trim(slot, lane.keep)
                            lengths[slot] = lane.keep
                check()
                return {slot: lane.text for slot, lane in lanes.items()}
            finally:
                # A stale batch can at most leave an exact prompt prefix and
                # expendable token guesses. Never return answers on cancellation.
                for slot, lane in lanes.items():
                    if lengths[slot] > len(lane.prompt):
                        backend.trim(slot, len(lane.prompt))
                    if lane.sampled:
                        self.drafts[slot] = lane.sampled
