"""Follow-up to a collapsed ordinal output. Synthetic only, no held scores."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare_goals as c


def run():
    # A model should be able to copy the requested card number across
    # rotations even without recourse to semantic disambiguation.
    info = {}
    with c.exclusive():
        before = c.memory()
        assert before['headroom'] >= 8500 and before['available'] >= 9500, before
        with c.BenchEngine('vulkan','vikhr') as engine, c.watch(engine,info):
            print(repr(engine._head),repr(engine._tail))
            engine.prime(c.INTENT)
            cards = ['Летняя кухня','Программа кинотеатра','Январские скидки','Зал скульптуры']
            for i in [1,2,3,0]:
                prompt = (c.SOURCE+'\n'.join(f'{j+1} {json.dumps(t,ensure_ascii=False)}'
                                            for j,t in enumerate(cards))
                          +'\nРечь: "Перейди на вкладку Программа кинотеатра"\nНомер:')
                assert cards[i]=='Программа кинотеатра'
                for kind in ('ordinal','free','copy'):
                    assert min(c.memory()[k] for k in ('headroom','available'))>=768
                    sample = prompt if kind!='copy' else f'Ответь одной цифрой {i+1}'
                    grammar = None if kind=='free' else 'root ::= "0" | "1" | "2" | "3" | "4"'
                    value = engine.ask(sample,36 if kind=='free' else 4,grammar=grammar,
                                       slot=1,current=lambda:True)
                    print(kind,i+1,repr(value),engine.ms,engine.usage,flush=True)
                engine.forget()
                cards.insert(0,cards.pop())
        assert c.descendants_clear() and info['samples'] and not info['unexpected']
    print(info)


if __name__ == '__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
    run()
