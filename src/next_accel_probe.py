"""Synthetic, text-only FLM prefix probes. No microphone, UI or action provider."""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
from time import perf_counter
from unittest.mock import patch

import psutil
from local_ai import Engine
from next_child import keep_child_local
from next_plan import CLASSIFY, MATCH, OPTIONS
from next_startup_check import NetworkCheck
import win32pdh as pdh


CASES = (
    ('где посмотреть как выращивать лук', 'find'),
    ('вернись на предыдущую вкладку', 'previous'),
    ('покажи самый конец страницы', 'bottom'),
    ('сколько длится курс по рисунку', 'find'),
    ('создай новую пустую вкладку', 'new'),
    ('перейди на другую вкладку', 'other'),
    ('как мне попасть на концерт', 'find'),
    ('к самому началу страницы', 'top'),
    ('покажи третью вкладку', 'index3'),
    ('не переключай ничего', 'blocked'),
)
LABELS = OPTIONS + tuple(('index'+str(i), 'Номер вкладки '+str(i)) for i in (1, 2, 3))
HEAD = '\n'.join([CLASSIFY, *(chr(65+i)+' '+label for i, (_, label) in enumerate(LABELS)),
                  'Пользователь:'])
EXE = Path.home()/'.cache/lemonade/bin/flm/npu/flm.exe'


@contextmanager
def server(mode):
    # Change only this process's launch arguments for the two synthetic cache
    # arms. Keep the original child environment, listener checks and API.
    if any(p.info['name'].lower() == 'flm.exe' for p in psutil.process_iter(['name'])
           if p.info['name']):
        raise RuntimeError('Run without any other FLM instance')
    popen = subprocess.Popen

    def launch(args, **kwargs):
        if args[:3] != [EXE, 'serve', 'qwen3.5:4b']:
            raise RuntimeError('Unexpected helper')
        if mode not in ('off', 'split-off'):
            args[args.index('--prefix-slots')+1] = '2'
            args[args.index('--prefix-cache-mb')+1] = '512'
            args += ['--prefix-min-gain', '4096']
        return popen(args, **kwargs)

    def own(engine):
        nonlocal job
        job = keep_child_local(engine.proc)

    job = engine = None
    try:
        start = perf_counter()
        with patch.object(subprocess, 'Popen', launch):
            engine = Engine(on_start=own)
        print(mode, 'load_ms', round(1000*(perf_counter()-start)), 'pid', engine.proc.pid, flush=True)
        yield engine
    finally:
        if engine:
            engine.close()
        if job:
            job.Close()


def post(engine, path, **params):
    body = dict(model=engine.model, temperature=0, max_tokens=1, **params)
    conn = engine.connection(15)
    try:
        start = perf_counter()
        conn.connect()
        if not any(c.status == 'LISTEN' and tuple(c.laddr) == ('127.0.0.1', engine.port)
                   for c in psutil.Process(engine.proc.pid).net_connections('tcp')):
            raise RuntimeError('Unverified listener')
        conn.request('POST', path, json.dumps(body).encode(),
                     {'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError('Prefix probe failed '+str(response.status))
        obj = json.load(response)
        engine.usage, engine.ms = obj['usage'], round(1000*(perf_counter()-start))
        return obj['choices'][0]
    finally:
        conn.close()


def separated(engine, text=None):
    # Test whether a constant assistant acknowledgement yields a reusable
    # token boundary before a second user message.
    messages = [dict(role='user', content=HEAD.rsplit('\n', 1)[0]),
                dict(role='assistant', content='Понял')]
    if text is not None:
        messages.append(dict(role='user', content='Пользователь: '+text+'\nБуква:'))
    choice = post(engine, '/v1/chat/completions', messages=messages,
                  chat_template_kwargs={'enable_thinking': False},
                  add_generation_prompt=text is not None, continue_final_message=text is None)
    return choice['message']['content'].strip()


def control():
    # Grow a single assistant message to force a token-for-token prefix.
    # This is a cache control only. Never put user speech into that role.
    with server('control') as engine:
        for suffix in ('', ' один', ' два', ' три'):
            post(engine, '/v1/chat/completions',
                 messages=[dict(role='user', content=HEAD.rsplit('\n', 1)[0]),
                           dict(role='assistant', content='Вариант'+suffix)],
                 chat_template_kwargs={'enable_thinking': False},
                 add_generation_prompt=False, continue_final_message=True)
            print('control', engine.ms, engine.usage, flush=True)


@contextmanager
def counters(pid):
    query = pdh.OpenQuery()
    try:
        names = pdh.EnumObjectItems(None, None, 'GPU Engine', pdh.PERF_DETAIL_WIZARD)[1]
        selected = {name: pdh.AddCounter(query, rf'\GPU Engine({name})\Utilization Percentage')
                    for name in set(names) if name.startswith(f'pid_{pid}_') and 'Compute' in name}
        peak = {name: 0. for name in selected}

        def sample():
            if selected:
                pdh.CollectQueryData(query)
                for name, counter in selected.items():
                    try:
                        value = pdh.GetFormattedCounterValue(counter, pdh.PDH_FMT_DOUBLE)[1]
                    except (pdh.error, pdh.counter_status_error):
                        continue
                    peak[name] = max(peak[name], value)

        if selected:
            pdh.CollectQueryData(query)
        yield sample
        print('compute % peaks by engine', peak, flush=True)
    finally:
        pdh.CloseQuery(query)


def run(mode):
    def prompt(text):
        return HEAD+' '+text+'\nБуква:'

    with server(mode) as engine:
        if mode == 'primed':
            post(engine, '/v1/completions', prompt='<|im_start|>user\n'+HEAD)
            print('prime', engine.usage, 'ms', engine.ms, flush=True)
        if mode == 'split':
            separated(engine)
            print('chat prime', engine.usage, 'ms', engine.ms, flush=True)
        elapsed, prefill, decode = [], [], []
        hits = reused = 0
        with counters(engine.proc.pid) as sample:
            for text, expected in CASES:
                answer = (separated(engine, text) if mode.startswith('split')
                          else engine.ask(prompt(text), limit=1))
                i = ord(answer)-65 if len(answer) == 1 else -1
                op = LABELS[i][0] if 0 <= i < len(LABELS) else '?'
                hits += op == expected
                elapsed.append(engine.ms)
                prefill.append(engine.usage['prefill_duration_ttft']*1000)
                decode.append(engine.usage['decoding_duration']*1000)
                reused += int(engine.usage['prompt_tokens_details']['cached_tokens'] > 0)
                sample()
                print(mode, len(elapsed), expected, op, engine.ms, engine.usage, flush=True)
            # Unscored probes use the ordinary prompt and repeat a separate
            # stage to test what happens after switching the instruction.
            topic = (MATCH+'\nA Нет подходящей темы\nB Сроки обучения\nC Собрание картин'
                     '\nПользователь: '+CASES[3][0]+'\nБуква:')
            for name, question in [('repeat', prompt(CASES[0][0])), ('stage', topic),
                                   ('stage_repeat', topic)]:
                letter = engine.ask(question, limit=1)
                sample()
                print(mode, name, letter, engine.ms, engine.usage, flush=True)
        print(mode, 'npu_lock', engine.npu_lock, 'hits', hits, 'of', len(elapsed),
              'first_ms', elapsed[0], 'rest_median_ms', median(elapsed[1:]),
              'prefill_median_ms', round(median(prefill[1:]), 1),
              'decode_median_ms', round(median(decode[1:]), 1), 'reused', reused,
              'rss_mib', psutil.Process(engine.proc.pid).memory_info().rss//1048576, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--split', action='store_true', help='Compare two-turn prompts')
    group.add_argument('--control', action='store_true', help='Test exact assistant continuations')
    options = parser.parse_args()
    print('FLM', (EXE.parent/'version.txt').read_text().strip())
    print('Static head SHA256', hashlib.sha256(HEAD.encode()).hexdigest())
    with NetworkCheck(psutil.Process()):
        if options.control:
            control()
        else:
            modes = ('split', 'split-off') if options.split else ('off', 'auto', 'primed')
            for variant in modes:
                run(variant)
