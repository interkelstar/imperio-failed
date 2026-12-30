"""One uninterrupted take per request. Every request starts with a new profile."""
from cases import Case
from briefs import layout


def seed(number):
    return 1023509 + 103 * number


def scenario(case):
    return 'Chrome', seed(int(case.key[1:])), False


CASES = (
    Case('b301', ('Можно на вкладку со звёздным залом',), ('hall',), .97),
    Case('b302', ('На одну вправо по вкладкам и там чуть прокрути вниз',),
         (layout(seed(302))[1], 'down'), 1.03),
    Case('b303', ('Открой вкладку про телескопы и найди где выдают линзы',),
         ('lenses', 'fact'), .94),
    Case('b304', ('Сейчас ничего вниз не листай',), (), 1.06),
    Case('b305', ('Покажи вкладку про спутники нет я имел в виду про телескопы',),
         ('lenses',), .96),
    Case('b306', ('А где здесь оставляют рюкзаки',), ('fact',), 1.02),
    Case('b307', ('На вкладку про парад планет пока не ходи',), (), .99),
    Case('b308', ('Совсем чуточку вниз хотя давай уж до конца страницы',), ('end',), .93),
    Case('b309', ('Загляни на самую правую вкладку и верни меня обратно',),
         (layout(seed(309))[-1], 'home'), 1.04),
    Case('b310', ('Давай на следующую вкладку а стой не надо',), (), 1.01),
    Case('b311', ('Узнай на вкладке про спутники когда начинается трансляция',),
         ('orbit', 'fact'), .98),
    Case('b312', ('Перейди на вкладку клуба астрономов и долистай до самого низа',),
         ('club', 'end'), 1.05),
    Case('b313', ('Он мне сказал перейди на соседнюю вкладку',), (), .96),
    Case('b314', ('Выбери вкладку про спутники и вниз до конца ой только чуть ниже',),
         ('orbit', 'down'), 1.02),
)


HOLD = frozenset(('b301', 'b303', 'b305', 'b307', 'b309', 'b310', 'b314'))
FACT_KEY = {'b303': 'desk', 'b306': 'bags', 'b311': 'broadcast'}
# The unchanged common adapter imports these even for a browser-only series.
FIELDS, FORMATS, DESKS = {}, {}, {}
