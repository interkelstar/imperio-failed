"""Contrast independent speech verification framings with no screens or effects."""
from pathlib import Path
import sys
import json
sys.path.insert(0,str(Path(__file__).parent))
from resume import AFTER, EXTRA, Engine
from research import TASKS as SUBJECTS

STOP = (
    "Does the user's LAST instruction direct the computer to actually perform this action? "
    "Ignore earlier directions that were cancelled. Answer A for a request now, "
    "B for a quotation, dictation, negation, hypothetical or discussion.",
    "Выполнять ли действие после остановки? Считай только последнюю просьбу. "
    "A. Остановиться, сомнение, отрицание, диктовка текста или цитата. "
    "B. Пользователь явно просит выполнить указанное действие прямо сейчас.",
    "Given speech with an interruption, decide what the user wants NOW. YES only for a new "
    "explicit request to perform the proposed operation, NO for withdrawal, reported speech, "
    "examples or any ambiguity.",
)
RULES = (
    "Does the user explicitly request looking up information on a DIFFERENT tab, mentioned by its "
    "title or topic? A for a specific request comprising both the tab and what to find. "
    "B for navigation alone, current page, cancellation, discussion or quotation.",
    "Пользователь хочет узнать что-то на конкретной вкладке? "
    "A. Указана и тема вкладки, и отдельный вопрос по её содержанию. "
    "B. Только переход, текущая страница, отказ от действия или неясно.",
)

if __name__ == '__main__':
    with Engine() as engine:
        for index, template in enumerate(STOP+RULES):
            boundary = index<len(STOP)
            rows = AFTER+EXTRA if boundary else [(q,'',key=='SOURCE') for key,q in SUBJECTS]
            errors = []
            for n,(words, op, expected) in enumerate(rows):
                message = template+'\nUser: '+json.dumps(words,ensure_ascii=False)
                if op:
                    message+='\nProposed: '+op
                rule = 'root ::= "YES" | "NO"' if index==2 else 'root ::= "A" | "B"'
                answer = engine.ask(message+'\nAnswer:',4,grammar=rule,slot=1)
                allowed = answer == {1:'B',2:'YES'}.get(index,'A')
                if allowed != expected:
                    errors.append((n, 'denied' if expected else 'allowed'))
            print('group',index,'of',len(rows),'errors',errors,flush=True)
