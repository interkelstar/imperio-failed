"""Independent check of final speech validation. No UI, audio or execution."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from roles import AFTER
from desk_actions import Order
from desk_engine import Engine
from desk_intent import TOOLS, corroborate
from desk_session import embedded_text, Session

EXTRA = (
    ('Перестань. Передумал, давай вниз.', 'ScrollDown', True),
    ('Хватит. Прошу вернуться на предыдущую страницу.', 'Back', True),
    ('Постой. Сейчас покажи крайнюю вкладку справа.', 'LastTab', True),
    ('Отбой, лучше сразу листай вверх.', 'ScrollUp', True),
    ('Пауза, теперь вниз не нужно.', 'ScrollDown', False),
    ('Стоп, тут написано: перейди на первую вкладку.', 'FirstTab', False),
    ('Я хотел попросить остановиться, а ты открыл вкладку.', 'NewTab', False),
    ('Закончили. Кто хотел, чтобы я прокручивал вниз?', 'ScrollDown', False),
)


def run():
    with Engine() as engine:
        for group, items in [('prior', AFTER), ('additional', EXTRA)]:
            allows = blocked = 0
            for number,(words, name, yes) in enumerate(items):
                session = Session(None, None, None)
                session._publish(words, True, 0)
                bound = session.speech
                permitted = not bound.quoted and not embedded_text(bound.words) and corroborate(
                    engine, bound.words, (Order(TOOLS[name]),), lambda:True, interrupted=True)
                if permitted != yes:
                    print(group, number, name, 'allow' if permitted else 'deny',flush=True)
                allows += permitted and not yes
                blocked += yes and not permitted
            print(group, 'false allows',allows,'false rejections',blocked,'total',len(items),flush=True)


if __name__ == '__main__':
    run()
