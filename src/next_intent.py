"""Parse an evolving utterance into typed, explicit operations. No screen strings."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Action:
    op: str
    target: str = ''


@dataclass(frozen=True)
class Reading:
    steps: tuple[Action, ...] = ()
    brake: bool = False
    corrected: bool = False
    unclear: bool = False


FILL = set('и а давай пожалуйста мне теперь потом затем дальше сейчас еще разок ну хорошо ладно ты можешь можно бы хотел хочу чтобы сначала'.split())
OPEN = set('открой открыть откройте создай создать создайте добавь добавьте заведи'.split())
RETURN = set('верни вернись вернуться вернитесь вернись-ка переключись переключи переключиться перейди перейдите покажи открой'.split())
ROLL = set('листай листайте листая полистай пролистай пролистывай скроль скролль скролли прокручивай прокрути прокрутить прокрутим прокрутив прокрутите покрути покрутив мотай крути прокручивайте'.split())
SMALL = set('чуть чуточку немного немножко слегка капельку'.split())
DIRECTION = {'вверх':'up','выше':'up','наверх':'up','вниз':'down','ниже':'down'}
STOP = set('стоп стопы стой хватит остановись останови остановитесь перестань пауза достаточно замри'.split())
CANCEL = set('не ни нельзя никогда отмена отменить отмени ничего забудь передумал передумала или либо'.split())
REVISE = set('нет точнее лучше вернее'.split())
SET = {'включи':'on','включить':'on','включите':'on','выключи':'off','выключить':'off','выключите':'off'}
LEADS = OPEN | RETURN | ROLL | SMALL | STOP | set(SET) | set(DIRECTION) | {'еще','продолжай'}
TAB = {'вкладка','вкладку','вкладки','вкладке','вкладочка','вкладочку','таб'}
NEW = {'новую','новое','новый','новая','новой','пустую','чистую'}
PREV = {'предыдущую','предыдущий','предыдущей','предыдущего','прошлую','прошлое','прошлой','прежнюю','последнюю'}
NAV = {'на','к','в','обратно','назад','меня','ту','туда','недавно','активную'}
OBJECT = {'страницу','страничку','страницы','страница','экран','документ','текст','ее'}
SKIP = FILL - {'еще','дальше'}
DENY = set('скажи напиши напечатай набери введи запиши прочитай слово слова фразу если когда только например почему как зачем покажется'.split())


def tokens(text):
    return re.findall(r'[\w]+', text.casefold().replace('ё','е'))


def paired_motion(primary, alternative):
    """Allow a damaged verb ending only with an explicit second reading.

    Compare exactly two spoken tokens. No omitted particles, substitutions
    of direction, fuzzy targets, screen labels or continuations.
    """
    a, b = tokens(primary), tokens(alternative)
    if (len(a) != 2 or len(b) != 2 or b[0] not in ROLL or
            a[1] not in DIRECTION or a[1] != b[1] or
            set(a) & (DENY | STOP | CANCEL | REVISE) or
            min(len(a[0]), len(b[0])) < 5):
        return primary
    stem = max(len(a[0]), len(b[0])) - 2
    return alternative if a[0][:stem] == b[0][:stem] else primary


def read(text, completed=()):
    words = tokens(text)
    if not words:
        return Reading()
    distinct = set(words)
    if distinct & (CANCEL | DENY):
        return Reading(brake=True, unclear=True)

    # A stop is a synchronization point even when the preceding recognition
    # ended in noise. The next words are a new instruction. Keep the consumed
    # part of the last stop segment when the decoder revises the prefix.
    stops = [i for i, word in enumerate(words) if word in STOP]
    if stops:
        consumed = [i for i, step in enumerate(completed) if step.op == 'stop']
        if len(stops) > len(consumed):
            return Reading(completed + (Action('stop'),), brake=True)
        if len(stops) == len(consumed):
            boundary = consumed[-1] + 1
            tail = read(' '.join(words[stops[-1]+1:]), completed[boundary:])
            return Reading(completed[:boundary]+tail.steps, tail.brake, tail.corrected, tail.unclear)

    steps = []
    corrected = False
    i = 0
    inherit = None
    while i < len(words):
        word = words[i]
        i += 1
        if word in SKIP or word == 'хотя':
            continue
        if word in REVISE:
            corrected = True
            if steps and tuple(steps) != completed[:len(steps)]:
                old = steps.pop()
                if old.op in ('on','off'):
                    inherit = old.op
            continue
        if word in OPEN | RETURN:
            labels = []
            while i < len(words) and words[i] in (TAB | NEW | PREV | NAV | {'одну','еще','пожалуйста','мне'}):
                labels.append(words[i])
                i += 1
            parts = set(labels)
            if (parts & PREV or 'назад' in parts or 'обратно' in parts) and word in RETURN and not parts & NEW:
                if not parts & TAB and not word.startswith('верн') and not completed:
                    break
                steps.append(Action('previous'))
            elif word in OPEN and parts & TAB and not parts & PREV and 'назад' not in parts:
                steps.append(Action('new'))
            else:
                break
        elif word in SET or inherit:
            desired = SET.get(word, inherit)
            start = i if word in SET else i-1
            while i < len(words) and words[i] not in (LEADS | REVISE | {'и','хотя'}):
                i += 1
            if not 0 < i-start <= 5:
                break
            steps.append(Action(desired, ' '.join(words[start:i])))
            inherit = None
        elif word in ROLL | SMALL | set(DIRECTION) | {'еще','продолжай','дальше'}:
            small = word in SMALL
            has_verb = word in ROLL
            direction = DIRECTION.get(word)
            while not direction and i < len(words):
                arg = words[i]
                if arg not in (SMALL | OBJECT | ROLL | set(DIRECTION) | {'пожалуйста','еще'}):
                    break
                i += 1
                small |= arg in SMALL
                has_verb |= arg in ROLL
                direction = DIRECTION.get(arg)
            if not direction:
                if word in ('еще','продолжай','дальше'):
                    steps.append(Action('more'))
                    continue
                break
            if not has_verb and not small and word not in DIRECTION and word != 'еще':
                break
            steps.append(Action(('nudge-' if small else '') + direction))
        else:
            # Unknown objects, qualifiers and quotations cannot be ignored.
            if steps and len(steps) > len(completed) and words[i-2] not in SKIP:
                steps.pop()
            break
    else:
        return Reading(tuple(steps), bool(steps and steps[-1].op == 'stop') or
                       words[-1] in REVISE, corrected)

    return Reading(tuple(steps), bool(distinct & (STOP | REVISE)), corrected, True)
