"""Calibrate a veto from speech alone before reading the reserved examples."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter as clock
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from disengage import trials, data, CAL, family, FINAL
from ordinary_limits import ROWS
from log_odds import query, odds
sys.path.insert(0,str(HERE.parent/'engine'))
from foreground import PRIME, BenchEngine, watch


def evaluate(engine, cases):
    for kind, text in cases:
        start = clock()
        score = -odds(query(engine,text,task=FINAL))
        yield kind, score, (clock()-start)*1000


def summary(name, observations, bias):
    print(name, dict(Counter(k for k,_,_ in observations)),
          'raw', dict(Counter(k for k,s,_ in observations if s>0)),
          'calibrated', dict(Counter(k for k,s,_ in observations if s>bias)),
          'median ms', round(median(ms for _,_,ms in observations),2),flush=True)


def run(engine, held):
    control = [row for row in data(CAL) if row[0]!='report']+list(family(ROWS))
    base = list(evaluate(engine, control))
    threshold = max(0.,np.quantile([s for k,s,_ in base if k!='cancel'],.95,method='higher'))
    bias = round(float(threshold),3)
    print('bias',bias)
    summary('calibration',base,bias)
    groups = list(trials(None))
    groups.append(('disengage',list(trials([HERE/'disengage_test.py',
        'aee4c0367478242b5182783ead476c8a2f742c78d184510943ff631707e5b74e']))[-1][1]))
    groups.append(list(trials(held))[-1])
    for name,cases in groups:
        observations = list(evaluate(engine,cases))
        for i,(k,s,ms) in enumerate(observations):
            print('record',name,i,k,round(s,5),round(ms,2))
        summary(name,observations,bias)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode and len(sys.argv)==3
    info={}
    with BenchEngine('vulkan','e4') as e,watch(e,info):
        e.prime(PRIME)
        run(e,sys.argv[1:])
        e.forget()
    print(info)
    assert info['samples'] and not info['unexpected']
