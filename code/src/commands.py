"""Narrow voice grammar. Never interpolate speech into a shell command."""
import re

VOCAB = {
'ru': """открой открыть покажи запусти пожалуйста мне папку в и из загрузки загрузок загрузка по дате времени изменения сначала новые последний последние самый свежий новый второй вторую предпоследний нет точнее лучше теперь не а отмена стоп файл документ пэ дэ эф п д ф пдф пи ди эй блютуз настройки калькулятор блокнот проводник документы рабочий стол удали отправь закрой третий первый""",
'en': """open show please launch start go to my the folder downloads download in from and sort by date modified newest first latest last pdf file no actually second instead one cancel stop do not delete send close third calculator notepad bluetooth settings explorer documents desktop""",
'pl': """otwórz pokaż pobrane folder pliki ostatni najnowszy drugi pdf nie anuluj stop kalkulator notatnik ustawienia bluetooth dokumenty pulpit usuń"""
}

VOCAB['ru'] += ' сверни разверни верни окно на весь экран'
VOCAB['en'] += ' minimize maximize restore window this'

WINDOW_WORDS=('restore','maximize','minimize')

def system_target(text):
    # Only complete, literal, local intents can reach the system review.
    if len(text.split())>3 or len(text.split())<2:
        return
    action=parse(text)
    names={'calculator':'Калькулятор','notepad':'Блокнот','explorer':'Проводник',
           'downloads':'Загрузки','documents':'Документы','desktop':'Рабочий стол',
           'bluetooth':'Параметры Bluetooth','settings':'Параметры Windows',
           'minimize':'Свернуть окно','maximize':'Развернуть окно','restore':'Восстановить окно'}
    if len(text.split())==3 and not (action in WINDOW_WORDS or action=='settings' or text.startswith(('open the ','открой папку ','открой рабочий ','открой настройки '))):
        return
    if action=='settings' and not any(w in text.split() for w in ('windows','виндовс')):
        return
    if action in names and not set(text.split()) & {'and','и','or','или'}:
        return action,names[action]

def parse(text, context=False):
    s = ' ' + text.lower().strip() + ' '
    def has(pattern):
        return re.search(r'(?<!\w)(?:' + pattern + r')(?!\w)', s)
    if has(r'отмена|стоп|stop|cancel|anuluj|удали|отправь|закрой|delete|send|close|usuń|третий|third|\[unk\]'):
        return ''
    second = list(re.finditer(r'\b(второй|вторую|предпоследний|second|drugi|последний|свежий|новый|latest|newest|last|первый|first|ostatni|najnowszy)\b',s))
    corrected = bool(second and second[-1][1] in ('второй','вторую','предпоследний','second','drugi'))
    if has('не|not|nie|нет|no') and not re.search(r'\b(нет|no|nie|а)\s+(?:the )?(?:второй|вторую|second|drugi|последний|latest)\b',s):
        return ''
    for action, phrase in [('maximize','разверни окно|разверни окно на весь экран|maximize (?:this )?window'),
                           ('restore','верни окно|restore (?:this )?window'),
                           ('minimize','сверни окно|minimize (?:this )?window')]:
        if re.fullmatch(phrase,s.strip()):
            return action
    if not (has('открой|открыть|покажи|запусти|open|show|launch|start|otwórz|pokaż') or (context and second)):
        return ''
    targets = [k for k,p in {
        'calculator':'калькулятор|calculator|kalkulator',
        'notepad':'блокнот|notepad|notatnik',
        'bluetooth':'блютуз|bluetooth',
        'settings':'настройки|settings|ustawienia',
        'documents':'документы|documents|dokumenty',
        'desktop':'рабочий стол|desktop|pulpit',
        'explorer':'проводник|explorer',
        'downloads':'загрузки|загрузках|загрузок|загрузка|downloads?|pobrane'
    }.items() if has(p)]
    if 'bluetooth' in targets and 'settings' in targets:
        targets.remove('settings')
    pdf = has('pdf|пдф|пэдээф|пэ дэ эф|п д ф|пи ди эф')
    if pdf or (context and second and not targets):
        if targets and targets != ['downloads']:
            return ''
        return 'pdf2' if corrected else 'pdf1'
    return targets[0] if len(targets)==1 else ''
