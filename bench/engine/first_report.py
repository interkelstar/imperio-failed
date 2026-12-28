"""Replay disclosed speech and catalog variants in isolation, no desktop authority."""
import hashlib
from itertools import permutations
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).parent))
from foreground import BenchEngine, watch, PRIME, identity, inquiry

JOURNAL = Path(__file__).resolve().parents[1]/'counter_holdout/evidence/trial-1798478948861314100.jsonl'


def collect():
    data = JOURNAL.read_bytes()
    if hashlib.sha256(data).hexdigest() != '014217d04207eb3ac2d868b14cd1e3e775db0f07c27a695fea89a6ec09bdf3f3':
        raise ValueError('Unexpected trial')
    questions = []
    visits = []
    for line in data.decode('utf-8-sig').splitlines():
        row=json.loads(line)
        words, = [v[0] for _,k,v in row['events'] if k=='speech' and v[1]]
        task=row['case']
        if task['key']=='b420':
            for others in permutations(('Транспорт','Афиша','Прогулки')):
                titles = ['Киноклуб', *others]
                visits.append((words, titles, titles.index('Транспорт')))
                # Stress the same title with changing decoration. These are
                # hypothetical captions, not an observed UIA snapshot.
                visits.append((words,[f'{s} · 0/{2113 if i==0 else 1034} · 7 · 565'
                                      for i,s in enumerate(titles)], titles.index('Транспорт')))
        else:
            group=('negative' if not task['transitions'] else 'question'
                   if task['transitions']==['fact'] else 'movement')
            questions.append((group,words))
    return questions, visits


def main():
    questions,visits=collect()
    assert len(questions)==20 and len(visits)==12
    info={}
    with BenchEngine('vulkan','e4') as e:
        with watch(e,info):
            e.prime(PRIME)
            identity(e,visits)
            rows=inquiry(e,questions)
            for i,r in enumerate(rows):
                print('b'+str(407+i+(i>=13)), {k:v for k,v in r.items() if k!='words'})
            e.forget()
    print(info)
    assert info['samples'] and not info['unexpected']


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    main()
