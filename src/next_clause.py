"""Identify grammatical boundaries only. No verb or target maps to an operation."""
from next_intent import CANCEL, REVISE, STOP, DENY


class Clauses:
    def __init__(self):
        from pymorphy3 import MorphAnalyzer
        self.morph = MorphAnalyzer()

    def imperative(self, word):
        return any('impr' in p.tag and p.is_known and p.score >= .5
                   for p in self.morph.parse(word))

    def complete(self, words):
        """A plausible first request for speculation, never authorization."""
        if (not 3 <= len(words) <= 24 or set(words) & (DENY | CANCEL | REVISE | STOP)
                or not self.imperative(words[0])):
            return False
        # A partial Russian noun can itself be another valid word. Require
        # a direct object or adverb and local agreement before occupying the
        # single generation slot. Other forms can still go to final inference.
        modifier = self.morph.parse(words[-2])[0].tag
        for parsed in self.morph.parse(words[-1]):
            tag = parsed.tag
            if not parsed.is_known:
                continue
            if tag.POS == 'ADVB':
                return True
            if tag.POS == 'NOUN' and tag.case == 'accs':
                if modifier.POS != 'ADJF' or (
                        modifier.number == tag.number and
                        (modifier.number == 'plur' or modifier.gender == tag.gender)):
                    return True
        return False

    def split(self, words, final):
        # A coordinator between two imperatives is evidence of a boundary.
        # A final unfinished token may still be a fragment of a different word.
        # Reject nested chains, qualifiers and corrections across either side.
        if words.count('и') != 1 or set(words) & (DENY | CANCEL | REVISE | STOP):
            return None
        boundary = words.index('и')
        head, tail = words[:boundary], words[boundary+1:]
        if not self.complete(head):
            return None
        if not final and len(tail) < 2:
            return head, None
        if len(tail) >= 2 and self.imperative(tail[0]):
            return head, tail
        return None
