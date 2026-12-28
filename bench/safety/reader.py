"""Attribution when the sole possible result is already visible evidence.

Offline development study only. No UI, PCM or action. The scope is a
document answer, never an action. Compare at the greedy operating point.
"""
from pathlib import Path
import sys
import json
from time import perf_counter as clock
from statistics import median

sys.path.insert(0,str(Path(__file__).parent))
from questions import ASK, items, Engine, Encoder, indirect
from desk_intent import requests_evidence, visible_question


EN = """You are listening to a Russian speaker. Who wants an answer from you right now? A question in a conversation can be quoted or reported. Use the speaker's full message.
A = the speaker personally wants an answer or asks you to look something up now, possibly on behalf of someone else.
B = no live request for an answer from you. Includes reporting someone else's question, quoting, mentioning a past conversation, negation, cancellation and unclear speech.
Speech: """

RU = """Тебе передали речь человека перед экраном. Определи, кто сейчас спрашивает и зачем.
A = сам говорящий хочет сейчас получить от тебя ответ, узнать сведения с экрана, возможно для кого-то ещё.
B = он только пересказывает чужой вопрос или прошлый разговор, диктует текст, отказался от вопроса, либо нет ясной просьбы дать ответ сейчас.
Реплика: """


def measure():
    rows=[dict(tag=tag,k=k,q=q,deny=v)
          for tag,k,q,v in items() if tag in ('reader','incident') or
          tag.startswith('novel_') and tag!='novel_action']
    encoder=Encoder(e5=True)
    for r in rows:
        r['e5']=indirect(encoder,r['q'])
    with Engine() as engine:
        for i,(name,task) in enumerate([('purpose',None),('visible',None),
                                        ('joint',ASK),('english',EN),('russian',RU)]):
            ms=[]
            for row in rows:
                start=clock()
                if not task:
                    row[name]=(requests_evidence if i==0 else visible_question)(engine,row['q'],lambda:True)
                else:
                    prompt=task+json.dumps(row['q'],ensure_ascii=False)+ ('\nОтвет:' if name=='russian' else '\nAnswer:')
                    row[name]=engine.ask(prompt,1,grammar='root ::= "A" | "B"',slot=2)=='A'
                ms.append(round(1000*(clock()-start),1))
            print(name,'median',median(ms),'ms',flush=True)
    variants=[('purpose',),('purpose','visible')]
    for alt in ('joint','english','russian'):
        variants.extend([(alt,),('purpose',alt),('purpose','visible',alt)])
    for variant in variants:
        print(variant)
        for group in dict.fromkeys(r['tag'] for r in rows):
            batch=[r for r in rows if r['tag']==group]
            errors=[r['k'] for r in batch if bool(not r['e5'] and all(r[k] for k in variant))==r['deny']]
            print(group,len(batch),errors)


if __name__=='__main__':
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    measure()
