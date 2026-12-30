"""Optional extra recognition for disputed follow-up speech only."""
from difflib import SequenceMatcher
from pathlib import Path
import re
from agent import navigation_clause,withdrawn

SMALL=Path(__file__).resolve().parents[1]/'.local'/'small'

def words(text):
    return re.findall(r'\w+',text.casefold().replace('ё','е'))

def navigation_speech(base,stream):
    """Recover a damaged scroll verb only with identical explicit direction."""
    a,b=words(base),words(stream)
    if (len(a)==len(b)==2 and b[0]=='прокрути' and a[1]==b[1] and b[1] in ('вверх','вниз')
            and len(a[0])==len(b[0]) and sum(x!=y for x,y in zip(a[0],b[0]))==1
            and not withdrawn(base) and not withdrawn(stream)):
        return stream
    return base

def split_noun(base,stream,decode):
    """Consider a word boundary error only at the end of a noun phrase."""
    a,b=words(base),words(stream)
    if (len(b)<7 or a[-2:]!=b[-2:] or b[-2]!='не' or len(b[-1])<3
            or withdrawn(' '.join(a[:-2]+b[:-2])) or any(c.isdigit() for c in base+stream)):
        return None
    clause=navigation_clause(' '.join(b[:-2]))
    if (not clause or navigation_clause(' '.join(a[:-2]))!=clause
            or len(b)-len(clause.split())<5):
        return None
    import pymorphy3
    morph=pymorphy3.MorphAnalyzer()
    def noun(word):
        return morph.word_is_known(word) and morph.parse(word)[0].tag.POS=='NOUN'
    if not noun(b[-3]) or not noun(b[-1]):
        return None
    joined=''.join(b[-2:])
    # Require the larger decoder to independently hear the identical letters
    # joined, with no change to the preceding words, verb or word order.
    alternative=words(decode())
    if (not alternative or alternative[:-1]!=b[:-2] or alternative[-1] not in (joined,joined+'ь')
            or withdrawn(' '.join(alternative))):
        return None
    valid=[w for w in (joined,joined+'ь') if noun(w) and morph.parse(w)[0].tag.case=='gent']
    if len(valid)==1:
        return ' '.join(b[:-2]+valid)


def preserve_veto(base,stream,chosen,repaired=False):
    """Return a blocked transcript for any unambiguous final veto."""
    if repaired or not chosen or withdrawn(chosen):
        return chosen,repaired
    if withdrawn(base):
        return base,False
    if withdrawn(stream):
        tokens=words(stream)
        # An isolated dangling particle may be an incomplete word. Keep the
        # complete pass visible but explicitly flag its approval as uncertain.
        if tokens[-1:] == ['не'] and not withdrawn(' '.join(tokens[:-1])):
            return chosen,True
        return stream,False
    return chosen,False


def reconcile(base,stream,decode):
    # Do not infer the meaning of cancellations, corrections or numbers.
    clause=navigation_clause(base)
    if not clause or clause!=navigation_clause(stream) or words(base)==words(stream):
        return base
    if any(c.isdigit() for c in base+stream):
        return base
    revised=decode()
    if withdrawn(revised):
        return ''  # Stop pending work if the extra pass hears a veto.
    if navigation_clause(revised)!=clause or any(c.isdigit() for c in revised):
        return base
    start=len(clause.split())+1
    original,reference,candidate=(words(t)[start:] for t in (base,stream,revised))
    if not original or not reference or not candidate:
        return base
    def agreement(tokens):
        return SequenceMatcher(None,tokens,reference,autojunk=False).ratio()
    if (candidate[0]==reference[0] and len(candidate)==len(reference)
            and agreement(candidate)>=2/3 and agreement(candidate)>agreement(original)):
        return revised
    return base
