"""Separate evidence, amount and direction after a visit. No input or GUI."""
import json
from pathlib import Path
from statistics import median
import sys
import time

sys.path.insert(0,str(Path(__file__).parent))
from arrival import Engine, BROWSER, PRIME, choices, plan, resolve_scope, MOVES, VISITS

LEFT = """Что требуется в итоге, когда нужная вкладка окажется перед человеком? Если он поправился, учти только последний вариант. Ответь по его словам без домыслов. Упоминание темы страницы само по себе не требует ни чтения, ни движения.
Искать — найти конкретные сведения на этой вкладке или ответить по ней.
Сдвинуть — немного прокрутить текст в ту или другую сторону.
Перелистнуть — переместиться на целый экран.
Край — попасть в самое начало или самый конец страницы.
Остаться — на вкладке делать нечего, непонятно, нет перехода, действие отменено или только процитировано.
Высказывание: """
DEMANDS = dict(Искать='answer',Сдвинуть='partial',Перелистнуть='page',Край='edge',Остаться='none')
POSITION = """Куда в конце концов человек хочет прокрутить открытую страницу? Учитывай последнее пожелание. Описания содержания и просьбы найти информацию сами по себе не обозначают прокрутку. Игнорируй отвергнутые действия.
Доступные варианты: """
OPTIONS = {'оставить на месте':'none','на экран вверх':'pageup','на экран вниз':'pagedown',
           'в самый верх':'top','в самый низ':'bottom','чуть ниже':'down','чуть выше':'up'}
TRAVEL = {'up':'partial','down':'partial','top':'edge','bottom':'edge',
          'pageup':'page','pagedown':'page','none':'none'}
ASK = """Говорящий хочет увидеть ответ на определённый вопрос из содержимого запрошенной вкладки? Да только для прямого запроса конкретных данных. Нет для перехода без вопроса, описания темы, движения, отмены и обсуждения чужой просьбы.
Речь: """


def value(engine,words,stem,mapping):
    msg = stem+json.dumps(words,ensure_ascii=False)+'\nОтвет:'
    res = engine.ask(msg,15,grammar='root ::= '+choices(mapping),slot=1)
    return mapping[res]


def collect(engine,words):
    t = time.perf_counter
    orders = plan(engine,words,context=BROWSER,location='none')
    bound = resolve_scope(engine,words,(),'none',orders,lambda:True)
    ops = tuple(o.op for o in bound)
    proposed = 'none'
    viable = bool(ops and ops[0] in VISITS)
    if viable and len(ops)==2:
        if ops[1] in MOVES:
            proposed = ops[1]
        elif ops[1] in ('read','find'):
            proposed = 'answer'
    start = t()
    category = value(engine,words,LEFT,DEMANDS)
    first = t()
    destination = value(engine,words,POSITION+', '.join(OPTIONS)+'.\nРечь: ',OPTIONS)
    second = t()
    fact = value(engine,words,ASK,{'Да':True,'Нет':False})
    end = t()
    # Neither projection can introduce a new or larger scroll.
    single = len(ops)==1 and viable
    observation = single and fact and category=='answer'
    direct = proposed
    amount = proposed
    if proposed in MOVES:
        if destination!=proposed:
            direct='none'
        if category!=TRAVEL[proposed]:
            amount='none'
    hybrid = 'answer' if observation else direct
    return dict(ops=ops,raw=proposed,category=category,destination=destination,fact=fact,
                observation=observation,direct=direct,amount=amount,hybrid=hybrid,
                delay=[round(1000*(b-a)) for a,b in zip((start,first,second),(first,second,end))])


def summarize(rows):
    for method in ('raw','direct','amount','hybrid'):
        print('summary',method, {tag:sum(r['gold']==r[method] and r['group']==tag for r in rows)
                               for tag in ('shift','repair','answer','other')},
              'false_move',sum(r[method] in MOVES and r[method]!=r['gold'] for r in rows),
              'false_read',sum(r[method]=='answer' and r['gold']!='answer' for r in rows))
    print('summary new',sum(r['observation'] and r['gold']=='answer' for r in rows),
          'false',sum(r['observation'] and r['gold']!='answer' for r in rows),
          'cost',list(map(median,zip(*(r['delay'] for r in rows[1:])))))


if __name__ == '__main__':
    from residual_cases import CASES
    assert len({q for _,q,_,_ in CASES})==48
    with Engine() as engine:
        engine.prime(PRIME)
        rows = []
        for i,(tag,speech,move,answer) in enumerate(CASES):
            assert move in MOVES|{'none'} and type(answer) is bool
            rows.append(dict(group=tag,index=i,gold='answer' if answer else move,**collect(engine,speech)))
            print(json.dumps(rows[-1]),flush=True)
        summarize(rows)
        history, = (Path(__file__).parents[1]/'marquee_holdout/evidence').glob('trial-*.jsonl')
        for row in map(json.loads,history.read_bytes().splitlines()):
            if row['case']['key'] in ('b223','b230'):
                s = [v[0] for _,k,v in row['events'] if k=='speech' and v[1]][-1]
                print('replay',row['case']['key'],collect(engine,s),flush=True)
