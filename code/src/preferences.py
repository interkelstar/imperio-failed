"""Immutable user policy and local capability discovery."""
from dataclasses import dataclass,asdict,replace
import json
from pathlib import Path
from speech import ROOT,MODELS

LOCAL=ROOT/'.local'
FLM=Path.home()/'.cache/lemonade/bin/flm/npu/flm.exe'
BASE='qwen3.5:4b'
LABELS={'qwen3.5:'+n+'b':'Qwen3.5 · '+n+'B' for n in ('0.8','4','9')}
VISION={'same':'FastFlowLM · как для задач','rai':'AMD · Gemma 4 E2B','qwen-vl':'AMD · Qwen3-VL 4B'}
ASR={'asr':'Whisper Base','small':'Whisper Small'}
MODIFIERS={16:4,160:4,161:4,17:2,162:2,163:2,18:1,164:1,165:1,91:8,92:8}
F8=119
COPILOT=134

def key_name(code,mods=0):
    name={27:'Esc',32:'Space',19:'Pause',45:'Insert',145:'Scroll Lock',134:'Copilot / F23'}.get(code)
    if not name:
        name='F'+str(code-111) if 112<=code<=135 else chr(code) if 48<=code<=90 else '?'
    return '+'.join([s for b,s in ((2,'Ctrl'),(1,'Alt'),(4,'Shift'),(8,'Win')) if b&mods]+[name])

def allowed_key(key,mods):
    if key==COPILOT:
        return mods==0
    if mods not in (0,1,2,4,3,5,6,7) or key in (123,):
        return False
    if 112<=key<=135 or key in (19,45,145):
        return not (key==115 and mods&1)
    return bool(mods in (3,5,6,7) and (48<=key<=57 or 65<=key<=90 or key==32))

def planners():
    result={}
    if FLM.is_file():
        for tag,name in LABELS.items():
            size=tag.split(':')[1][:-1]
            path=Path.home()/'.flm/models'/('Qwen3.5-'+size+'B-NPU2')
            if all((path/f).is_file() for f in ('model.q4nx','vision_weight.q4nx','tokenizer.json','config.json')):
                result[tag]=name
    return result

def vision_models():
    out={'same':VISION['same']}
    if (LOCAL/'rai/py/python.exe').exists():
        for k,d in [('rai','rai/gemma'),('qwen-vl','amd')]:
            if (LOCAL/d/'genai_config.json').is_file():
                out[k]=VISION[k]
    return out

def languages():
    return {k:v for k,v in MODELS.items() if (LOCAL/('vosk-model-small-'+v)/'am/final.mdl').is_file()}

def finals():
    return {k:v for k,v in ASR.items() if (LOCAL/k/'model.bin').is_file()}

@dataclass(frozen=True)
class Prefs:
    lang:str='ru'
    mic:str=''
    final:str='asr'
    planner:str=BASE
    vision:str='same'
    context:int=4096
    warm:bool=True
    standby:int=300
    key:int=F8
    mods:int=0
    toggle:bool=False
    cancel:int=27
    reserve:bool=False
    policy:str='balanced'
    early:bool=True
    continuous:bool=True
    images:bool=True
    pixels:bool=False
    follow:bool=True
    timeout:int=130
    top:bool=False

    @property
    def shortcut(self):
        return key_name(self.key,self.mods)

    @property
    def early_allowed(self):
        return self.early and self.continuous

    def validate(self):
        if any(type(value)!=type(getattr(Prefs(),key)) for key,value in asdict(self).items()):
            raise ValueError('Повреждены настройки')
        if (self.lang not in languages() or self.final not in finals() or self.planner not in planners()
                or self.vision not in vision_models()):
            raise ValueError('Модель не найдена на диске')
        if (self.context not in (2048,4096,8192) or self.standby not in (0,90,300,900)
                or self.timeout not in (45,90,130,240) or self.policy not in ('balanced','direct')):
            raise ValueError('Проверьте параметры работы')
        if (not allowed_key(self.key,self.mods) or self.cancel not in (27,117,118,120,121)
                or self.key==self.cancel or (self.key==COPILOT and self.reserve)):
            raise ValueError('Недопустимая клавиша или конфликт с отменой')
        if self.policy=='direct' and (self.toggle or not self.early_allowed):
            raise ValueError('Без подтверждений нужны удержание, ранние действия и наблюдение')
        if self.pixels and (not self.images or not self.continuous):
            raise ValueError('Для кадров нужны зрение и наблюдение')
        return self

def read(store):
    try:
        if store.contains('alpha'):
            data=json.loads(store.value('alpha'))
            if data.get('policy')=='review':
                data['policy']='balanced'
                return Prefs(**data).validate(),'Режим изменён. Проверьте подтверждения перед продолжением.'
            return Prefs(**data).validate(),''
        old=Prefs(lang=store.value('lang','ru'),warm=store.value('warm',True,type=bool),
                  early=store.value('early',True,type=bool),top=store.value('top',False,type=bool),
                  pixels=store.value('visual',False,type=bool),standby=store.value('standby',300,type=int))
        if store.value('plain',False,type=bool):
            return old.validate(),'Диктовка перенесена в проверку речи. Запуск на паузе.'
        return old.validate(),''
    except Exception:
        return Prefs(),'Настройки недоступны. Восстановлены рекомендуемые значения.'

def save(store,prefs):
    prefs.validate()
    store.setValue('alpha',json.dumps(asdict(prefs),ensure_ascii=False))
    store.sync()
    if store.status().value:
        raise OSError('Не удалось сохранить настройки')
