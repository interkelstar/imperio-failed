"""Repeat the disclosed comparison with a label before the constrained output.

No command language. The public user prompts, scene order, questions and
model inputs stay fixed. Only the assistant's output prefix varies.
"""
import json
from pathlib import Path
import sys
from time import perf_counter as clock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare_goals as c


def ask(engine,prompt,labels,slot):
    state = c.memory()
    if min(state['headroom'],state['available']) < 768:
        raise MemoryError(state)
    prefix = 'Номер: ' if slot==1 else 'Ответ: '
    started = clock()
    grammar = 'root ::= '+' | '.join(json.dumps(s) for s in labels)
    value = engine.ask(prompt,4,grammar=grammar,slot=slot,current=lambda:True,prefix=prefix)
    assert value.startswith(prefix) and value[len(prefix):] in labels
    return value[len(prefix):],round(1000*(clock()-started),2)


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    c.ask = ask
    c.run(*sys.argv[1:])
