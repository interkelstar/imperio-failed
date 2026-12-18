"""Local-only diagnostics. The export accepts no free-form strings."""
import json,time,threading,io
import psutil
from preferences import LABELS,ASR,VISION
from residency import pool

def memory():
    total=psutil.Process().memory_info().rss
    engine=pool.engine
    if engine and engine.proc.poll() is None:
        try:
            total+=psutil.Process(engine.proc.pid).memory_info().rss
        except psutil.Error:
            pass
    return round(total/2**20)

def sample(p):
    from PIL import Image,ImageDraw,ImageFont
    from types import SimpleNamespace
    from rai_bridge import Isolated
    image=Image.new('RGB',(480,220),'white')
    ImageDraw.Draw(image).text((65,60),'CODE   527',font=ImageFont.truetype('arial.ttf',54),fill='black')
    buf=io.BytesIO()
    image.save(buf,format='PNG')
    question='Read the three digits on this image. Answer with digits only.'
    t=time.perf_counter()
    with pool.lease() as engine:
        if not engine.ask('Reply only OK',limit=10):
            raise RuntimeError()
        if p.vision=='same':
            result=engine.ask(question,buf.getvalue(),limit=24)
        else:
            session=SimpleNamespace(mode=p.vision,cancel=threading.Event())
            result=Isolated(session).ask(question,buf.getvalue())
    if not result:
        raise RuntimeError()
    return ('Код 527 распознан' if '527' in result else 'Ответ получен, код 527 не распознан')+f' · {time.perf_counter()-t:.1f} с'

def summary(s,p,reason):
    safe={'capture_start','mic_open','capture_end','partial','revision_start','revision_end',
          'ui','semantic_start','semantic_end','semantic_use','stale_plan','verified','cancel',
          'dispatch','reviewed_dispatch','vision_start','vision_end','read_start','read_end',
          'handoff','correction','stale_visual','system_review','alternate_review','observer_error'}
    times={}
    for e in s.trace:
        if e['event'] in safe:
            row=times.setdefault(e['event'],[0,int(e['ms']),0])
            row[0]+=1
            row[2]=int(e['ms'])
    return json.dumps(dict(version='0.1-alpha',lang=p.lang if p.lang in ('ru','en','pl') else '?',
            model=p.planner if p.planner in LABELS else '?',vision=p.vision if p.vision in VISION else '?',
            final=p.final if p.final in ASR else '?',nodes=int(s.observed),failed=bool(s.failed),
            reason=reason if reason in ('cancel','focus','error','finished','review','expired','pause','input','replace','timeout') else 'other',
            count_first_last_ms=times),indent=2)

class Diagnostics:
    def __init__(self):
        self.enable(False)
    def enable(self,on):
        self.enabled=on
        self.report=''
        self.detail=''
        self.key=''
        self.scope=''
        self.reason=''
        self.level=0
    def update(self,panel,reason=''):
        if not self.enabled or not panel.session:
            return
        s=panel.session
        p=panel.prefs
        self.level=max(self.level,s.level)
        self.report=summary(s,p,reason)
        self.reason=reason
        state='открыт' if s.opened else 'закрыт'
        intent=s.goal or s.draft
        phases=[e for e in s.trace if e['event'] in ('semantic_use','verified','dispatch','reviewed_dispatch','semantic_start','vision_start','stale_plan','revision_end','system_review')]
        step=phases[-1] if phases else {}
        timing=' · '.join(str(e['ms'])+' мс '+{'capture_end':'звук','revision_end':'текст','verified':'проверка'}[e['event']]
                          for e in s.trace if e['event'] in ('capture_end','revision_end','verified'))
        gate=''
        if panel.gate:
            gate=('Подтверждение · переход в новое окно' if panel.stage=='Review / window'
                  else 'Подтверждение · действие Windows' if panel.stage=='Review / system'
                  else 'Подтверждение · проверка каждого действия' if p.policy=='review'
                  else 'Подтверждение · проверьте расшифровку' if s.check_word
                  else 'Подтверждение · действие вне автоматической навигации')
        state='открывался' if not s.opened and any(e['event']=='mic_open' for e in s.trace) else state
        self.detail='\n'.join([
            f'{self.key}    Микрофон {state} · пик {self.level}    {self.scope} · UIA {s.observed}',
            'Поток   '+(s.stream_final or s.draft or '…')[:180],
            'Итог   '+(s.beam_final or '…')[:180],
            'Задача   '+intent[:180],
            'План   '+str(step.get('operation',''))+'  '+panel.status.text()[:84],
            ('Предложение   ' if panel.gate else 'Результат   ')+panel.text.text()[:150],gate,timing[-155:],
            {'focus':'Смена окна','error':'Ошибка','input':'Ввод пользователя','cancel':'Отмена',
             'timeout':'Время истекло','pause':'Пауза','finished':'Завершено','replace':'Новая команда'}.get(reason,'')])
