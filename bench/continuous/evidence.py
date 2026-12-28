"""Synthetic source selection and answer validation without personal pages."""
from contextlib import ExitStack
from time import sleep
import sys
import json

from check_desktop_browser import Browser
from check_desktop_flow import sound, trial
from desk_resident import Engine, screen_models, Worker, PRIME
from next_uia import View, U

TITLE = ('Главная', 'Правила посещения', 'Зимняя оранжерея', 'Обновление экспозиции')
FACT = 'Минимальная температура ночью составляет семнадцать градусов.'
QUESTION = 'На вкладке про оранжерею найди какая там температура по ночам'


def visible(b):
    if not b.window.valid():
        raise RuntimeError('Test focus lost')
    view = View(b.hwnd)
    el = view.api.ElementFromHandle(b.hwnd)
    cond = view.api.CreatePropertyCondition(U.UIA_ControlTypePropertyId,U.UIA_TextControlTypeId)
    rows = el.FindAllBuildCache(U.TreeScope_Descendants,cond,view.cache)
    return any(not rows.GetElement(i).CachedIsOffscreen and rows.GetElement(i).CurrentName == FACT
               for i in range(rows.Length)) and b.window.valid()


def main():
    clip = sound(QUESTION)
    with ExitStack() as stack:
        worker = Worker(desktop=True)
        stack.callback(worker.close)
        e = stack.enter_context(Engine())
        e.prime(PRIME)
        m = screen_models()
        infer = e.ask
        def ask(*args, **kw):
            outcome = infer(*args,**kw)
            print('semantic',e.ms, args[0][:28], outcome,flush=True)
            return outcome
        e.ask = ask
        for expected in [True,False]:
            body = ['<h1>'+name+'</h1><p>Общие сведения</p><div style="height:3200px"></div>'
                    '<h2>Климат</h2><p>'+(FACT if expected and n==2 else 'Пальмы и фикусы.')+'</p>'
                    '<div style="height:1500px"></div>' for n,name in enumerate(TITLE)]
            with Browser(TITLE,body=body) as b:
                print('initial',b.title(),flush=True)
                assert b.title().startswith(TITLE[0]) and not visible(b)
                s = trial(b,worker,lambda:(e,m),clip)
                sleep(.4)
                reached = b.title().startswith(TITLE[2])
                seen = visible(b)
                ok = (expected and reached and seen and s.message==FACT and s.outcome=='done'
                      or not expected and not seen and s.outcome=='error' and s.message!=FACT)
                print('fact',expected,'result',ok,'reached',reached,'visible',seen,flush=True)
            e.forget()


if __name__ == '__main__':
    main()
