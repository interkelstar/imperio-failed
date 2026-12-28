"""Calibrate a title veto from out-of-topic predictions, never from test cases."""
import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter as clock

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from publication_probe import population, Encoder, joint, collect, fit, dev, LAB, load, offline
from contrast_source import score, BenchEngine, watch, PRIME

TRAIN='0d652043a853b82fe5e97bc06a3b778009ed195ea2ece4049320997fe833ee9a'
HELD='c1fee886bc15849e82639e70572a97eab70f8bc9d4c086cc0a076df610420d3c'
LOG='b39309af57f22a8263688438e0a440ea7b611cc25c19333d8619506e399c0916'


def predict(parts,y,training,target):
    # Standardize each representation by its training-set radius.
    blocks=[]
    for part in parts:
        block=part[training]
        radius=np.sqrt(np.mean(((block-block.mean(0))**2).sum(1)))
        assert radius>0
        blocks.append(part/radius)
    x=np.hstack(blocks)
    center,direction=fit(x[training],y[training])
    return (x[target]-center)@direction


def calibrate(encoder,train,cases):
    parts=collect(encoder,joint,[*train,*cases])
    y=np.array([-1 if r[0]=='other' else 1 for r in train])
    heldout=np.zeros(len(y))
    # Keep every variation of a topic together.
    ids=np.arange(len(train))
    for fold in range(6):
        hold=(ids//7)%6==fold
        heldout[hold]=predict(parts,y,ids[~hold],ids[hold])
    scores=predict(parts,y,ids,np.arange(len(y),len(y)+len(cases)))
    # Fit a two-parameter likelihood ratio from out-of-fold predictions.
    # Balance the classes, no assumed prevalence of wrong publications.
    x=np.column_stack((heldout,np.ones(len(y))))
    weights=np.where(y>0,.5/(y>0).sum(),.5/(y<0).sum())
    theta=np.zeros(2)
    for _ in range(25):
        q=1/(1+np.exp(np.clip(y*(x@theta),-50,50)))
        gradient=x.T@(weights*y*q)-theta/len(y)
        curvature=(x.T*(weights*q*(1-q)))@x+np.eye(2)/len(y)
        theta+=np.linalg.solve(curvature,gradient)
    assert np.isfinite(theta).all() and theta[0]>0
    print('fold classifier',theta,'train signs',Counter(zip(y.tolist(),(heldout>0).tolist())),flush=True)
    return scores*theta[0]+theta[1]


def report(data):
    for kind in ('direct','here','named','other'):
        selected=[r for r in data if r['type']==kind]
        print(kind,len(selected))
        for key in ('baseline','e5','pair'):
            kept=[r['i'] for r in selected if r[key]>0]
            print(key,len(kept),kept if kind=='other' else '')
    for key in ('e5','pair'):
        assert all(r['baseline']>=r[key] for r in data)
        passed=all(r[key]<=0 for r in data if r['type']=='other')
        for kind in ('direct','here','named'):
            group=[r for r in data if r['type']==kind and r['baseline']>0]
            passed &= len(group)>0 and 5*sum(r[key]>0 for r in group)>=4*len(group)
        print(key,'eligible',passed)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--held',type=Path)
    args=parser.parse_args()
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    fit_data=load(HERE/'publication_fit.py',TRAIN,60)
    train=list(population(fit_data))
    cases=dev()
    if args.held:
        from dispatch_batch import owner
        info={}
        blind=load(args.held,HELD,100)
        assert Counter(r[0] for r in blind)==dict(direct=20,here=20,named=20,other=40)
        assert {r[1] for r in blind}.isdisjoint(r[1] for r in (*train,*cases))
        cases=blind
        with owner(),BenchEngine('vulkan','e4') as e,watch(e,info):
            e.prime(PRIME)
            # Direct measurement of two scores within the worker on synthetic data.
            e._screen=True
            scores=[score(e,speech,title) for _,speech,title,*_ in cases]
            e.forget()
        assert info['samples'] and not info['unexpected']
        print('held byline',info,flush=True)
    else:
        data=(LAB/'contrast-799881474.jsonl').read_bytes()
        assert sha256(data).hexdigest()==LOG
        controls=list(map(json.loads,data.splitlines()))
        assert all(r['i']==i and r['type']==case[0] for i,(r,case)
                   in enumerate(zip(controls,cases,strict=True)))
        scores=[r['actual'] for r in controls]
    sys.addaudithook(offline)
    corrections=[]
    for e5 in (True,False):
        enc=Encoder(e5=e5)
        corrections.append(calibrate(enc,train,cases))
        del enc
    results=[]
    for i,((kind,*_),base,left,right) in enumerate(zip(cases,scores,*corrections,strict=True)):
        results.append(dict(i=i,type=kind,baseline=base,e5=base+min(0.,left),
                            pair=base+min(0.,(left+right)/2)))
    report(results)
    out=LAB/f'conditional-{int(clock()*1000)}.json'
    with out.open('x') as stream:
        json.dump(results,stream)
    print(out.name)


if __name__=='__main__':
    main()
