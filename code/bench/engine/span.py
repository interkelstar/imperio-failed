"""Read synthetic journals only. Quantify semantic tab evidence without a controller."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE/'acceptance'),str(HERE/'portability')]
import sea, pages
from desk_resident import screen_models
from next_relevance import clear_winner


def evaluate(file, encoder):
    lines = [json.loads(v) for v in file.read_text(encoding='utf8').splitlines()]
    mini = encoder.comparison
    for row in lines:
        if 'before' not in row or not row['case']['key'].startswith('b'):
            continue
        selected = row['before']['order']
        lookup = pages.PAGES if 'piano' in selected else sea.PAGES
        observed = [lookup[key][0]+' · 0/'+str(2100+5*i) for i,key in enumerate(selected)]
        phrases = [pair[0] for _,e,pair in row['events'] if e=='speech']
        print(row['case']['key'],row['case']['transitions'],flush=True)
        for plain in (False,True):
            labels = [lookup[key][0] for key in selected] if plain else observed
            a = mini.encode(phrases) @ mini.encode(labels).T
            b = encoder.encode(['query: '+w for w in phrases]) @ encoder.encode(
                ['passage: '+n for n in labels]).T
            best = (-1.,'')
            confident = []
            for n,(x,y) in enumerate(zip(a,b)):
                top = int(x.argmax())
                if top != int(y.argmax()) or top == 0:
                    continue
                gap = lambda z: z[top]-sorted(z)[-2]
                if x[top] > best[0]:
                    best = (x[top],f'{selected[top]} {round(x[top],3)}+{round(gap(x),3)} '
                                      f'{round(y[top],3)}+{round(gap(y),3)} {n}')
                if clear_winner(x,top,.4,.12) and (clear_winner(y,top,.84,.04) or
                        clear_winner(x,top,.55,.25) and clear_winner(y,top,.80,.03)):
                    confident.append((n,selected[top]))
            print('simple' if plain else 'decorated',len(phrases),best[1],confident,flush=True)


if __name__ == '__main__':
    model = screen_models()
    for path in sys.argv[1:]:
        evaluate(Path(path),model)
