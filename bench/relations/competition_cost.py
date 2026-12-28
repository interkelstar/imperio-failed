"""Retrospective CPU corroboration on the released tab resolution study."""
from pathlib import Path
import sys
import json
from time import perf_counter as clock
from statistics import median

from desk_resident import screen_models
from desk_match import distinct
from desk_ground import comparable
sys.path.insert(0,str(Path(__file__).parent))
from competition_cases import CASES


def strong(retrieval, words, labels, chosen):
    matrix = retrieval.comparison.encode([words,*labels])
    left = matrix[1:] @ matrix[0]
    right = retrieval.scores(words, labels)
    return bool(distinct(left,right,chosen))


def run():
    runtime = screen_models()
    logs = (Path(__file__).resolve().parents[2]/'.local/independent/competition.txt').read_text('utf-8-sig')
    rows = [json.loads(row.partition(' ')[2]) for row in logs.splitlines() if row[:1].isdigit()]
    assert len(rows)==len(CASES)==48
    for kind in ('exact','strong','mixed'):
        checks, correct, wrong, times = 0,0,0,[]
        for (group,words,titles,active,op,expected),row in zip(CASES,rows):
            _, truth, choice, selective, verified, contested, costs = row
            assert truth==expected
            final=choice
            if choice is not None:
                now=clock()
                if kind=='exact':
                    skip = comparable(titles[choice]) in comparable(words)
                elif kind=='strong':
                    skip = strong(runtime,words,titles,choice)
                else:
                    skip = (comparable(titles[choice]) in comparable(words)
                            or strong(runtime,words,titles,choice))
                times.append(1000*(clock()-now))
                if not skip or contested:
                    checks+=1
                    final=verified
            correct+=final==expected
            wrong+=final is not None and final!=expected
        print(kind, correct, wrong, checks, round(median(times),2))


if __name__ == '__main__':
    run()
