"""Independent, synthetic D1 comparison. No input registration or effect provider."""
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
from time import perf_counter, sleep

import psutil

ROOT = Path(__file__).resolve().parents[1]/'.local/next-decision'
OPTIONS = {'schedule': 'Афиша и расписание', 'cancel': 'Условия отмены брони',
           'school': 'Экскурсии для школьников', 'other': 'Switch to the other tab',
           'second': 'Select tab number 2', 'previous': 'Go back to previous tab',
           'bottom': 'End of page', 'down': 'Scroll down', 'none': 'No relevant match'}
QUESTIONS = (
    ('Подскажи, во сколько начинается представление', 'schedule'),
    ('Где можно вернуть билеты', 'cancel'),
    ('Пойдем на другую вкладку', 'other'),
    ('Переключись на вторую вкладку', 'second'),
    ('на предыдущую', 'previous'),
    ('прокрутив самый низ', 'bottom'),
    ('листай вниз', 'down'),
    ('Хочу узнать, когда открывается гардероб', 'none'),
    ('мне про солнце', 'none'),
    ('покажи что там ниже', 'down'),
    ('Перекинь меня туда, где все про детскую программу', 'school'),
    ('На каком языке говорить', 'none'),
    ('Хочу посмотреть, что будут ставить вечером', 'schedule'),
)


def main():
    folder = ROOT/'models/D1-Omni-600M-NPU2'
    for name in ('config.json', 'tokenizer.json', 'tokenizer_config.json', 'model.safetensors'):
        if not (folder/name).is_file():
            raise FileNotFoundError('Run Prepare-Decision.ps1')
    proxy = 'http://127.0.0.1:1'
    env = dict(os.environ, USERPROFILE=str(ROOT), HOME=str(ROOT), FLM_DISABLE_UPDATE_CHECK='1',
               FLM_MODEL_PATH=str(ROOT), HTTPS_PROXY=proxy, HTTP_PROXY=proxy, ALL_PROXY=proxy,
               NO_PROXY='localhost,127.0.0.1')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    proc = subprocess.Popen([ROOT/'bin/flm.exe', 'serve', '--decision', 'd1-omni:600m',
                             '--host', '127.0.0.1', '--port', str(port)], cwd=ROOT, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        def owned():
            return proc.poll() is None and any(
                c.status == 'LISTEN' and tuple(c.laddr) == ('127.0.0.1', port)
                for c in psutil.Process(proc.pid).net_connections('tcp'))
        for _ in range(120):
            if owned():
                break
            sleep(.25)
        hits = 0
        for speech, expected in QUESTIONS:
            body = {'state': speech, 'questions': {'destination': dict(
                type='choice', criteria=OPTIONS,
                instructions='Select the navigation destination that best matches the user intent.')}}
            client = http.client.HTTPConnection('127.0.0.1', port, timeout=15)
            try:
                client.connect()
                if not owned():
                    raise RuntimeError('Unverified model server')
                started = perf_counter()
                client.request('POST', '/v1/systemone', json.dumps(body, ensure_ascii=False).encode(),
                               {'Content-Type': 'application/json'})
                choice = json.load(client.getresponse())['answers']['destination']['choice']
                hits += choice == expected
                print(speech, expected, choice, round(1000*(perf_counter()-started)), flush=True)
            finally:
                client.close()
        print('Correct', hits, 'of', len(QUESTIONS))
    finally:
        proc.terminate()
        proc.wait()


if __name__ == '__main__':
    main()
