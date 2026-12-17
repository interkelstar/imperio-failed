"""Optional extra recognition for disputed follow-up speech only."""
from difflib import SequenceMatcher
from pathlib import Path
import re
from agent import navigation_clause,withdrawn

SMALL=Path(__file__).resolve().parents[1]/'.local'/'small'

def words(text):
    return re.findall(r'\w+',text.casefold().replace('ё','е'))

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
