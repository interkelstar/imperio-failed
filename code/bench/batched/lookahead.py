"""A guess is a single token ID. It never advances the sampler or supplies a decision."""
import json


class FirstPiece:
    """Track only ambiguous first pieces from the actual browser grammar.

    The serial control keeps exactly the same history and reports potential
    hits. Only the treatment adds a logit row. A canceled pass with no sampled
    ID cannot teach a guess. No byte comparison substitutes for ID equality.
    """
    def __init__(self, grammar, names, enabled):
        self.grammar, self.names, self.enabled = grammar, tuple(names), enabled
        self.clear()

    def clear(self):
        self.context = self.words = self.guess = None

    def applies(self, request):
        return (request.slot == 0 and request.prefix == '["'
                and request.grammar == self.grammar and request.limit > 1)

    def begin(self, request, space, stats):
        if not self.applies(request):
            if request.slot == 0:
                self.clear()
            return []
        context, _, quoted = request.prompt.partition('Speech: ')
        words = json.loads(quoted)
        if (self.context != context or not self.words
                or not words.startswith(self.words) or words == self.words):
            self.guess = None
        self.context, self.words = context, words
        stats['browser'] += 1
        if not space or self.guess is None:
            return []
        stats['eligible'] += 1
        if not self.enabled:
            return []
        stats['lookahead'] += 1
        return [self.guess]

    def observe(self, request, token, piece, stats):
        if not self.applies(request):
            return
        if isinstance(piece, bytes):
            piece = piece.decode('ascii')
        stats['sampled_first'] += 1
        if stats['eligible'] and self.guess == token:
            stats['same_id'] += 1
        ambiguous = piece and sum(name.startswith(piece) for name in self.names) > 1
        self.guess = token if ambiguous else None
        if ambiguous:
            stats['ambiguous'] += 1
