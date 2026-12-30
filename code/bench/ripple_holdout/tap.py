"""Model the down bits accompanying the private tap callbacks of the .27 test."""
import json
from pathlib import Path
import sys
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import trial
finally:
    sys.path.pop(0)
from trial import check, digest, write

SEAL = 'df67cd9949306d9474175b831133155883ed0d10031cfa9921c630c6e14a4008'
PACKAGE = '39f152253adc90e0aea0ade0ef00a53b2018327b22323f47a8e35f67e43d9e55'
BANK = 'e60aef30c6c09bf0bef86b39710acb787d9da612a08378e6688ef0a0cb343549'
FIRST = HERE/'evidence/preactivation'


def baseline():
    suite = trial.verify(SEAL)
    check(digest(FIRST/'interrupted.json') ==
          '55fdfd7e62369be93f4072c94a4e308cd0abbedffed4b420611c6920fcfd5375')
    check(digest(FIRST/'error.json') ==
          '45bf1f796db391c62ce9cce7d9208a382764082e89b71d9df0c68258fd67bac9')
    check(not (FIRST/'receipts.jsonl').read_bytes() and
          json.loads((FIRST/'inventory.json').read_bytes())['inventory'] == PACKAGE)
    interrupted = json.loads((FIRST/'interrupted.json').read_bytes())
    check(interrupted['key'] == next(iter(suite.TASKS)) and not interrupted['lost']
          and not any(interrupted[k] for k in ('events','ages','lags','attempts','reviews','blocked')))
    check(digest(trial.bank.BANK) == BANK and trial.bank.audit(suite, SEAL)
          == json.loads((FIRST/'sound.json').read_bytes()))
    return suite


def callbacks(base, hold, log):
    class Synchronized(base):
        def chord(self, *, ending=False):
            key = self.record.case.key
            if key in hold:
                return super().chord(ending=ending)
            ctrl, primary = self.ctrl, self.F8
            panel, real = self.host.panel, self.ui.user
            original = panel.key
            states, polls, pressed = [], [], set()
            log.append(dict(key=key, ending=ending, states=states, polls=polls))

            class Sample:
                def __getattr__(self, field):
                    return getattr(real, field)

                def GetAsyncKeyState(self, code):
                    value = real.GetAsyncKeyState(code)
                    if code in pressed:
                        check(not (value & 0x8000), 'Unexpected concurrent physical input')
                        polls.append([len(states), code == ctrl])
                        return value | 0x8000
                    return value

            def forward(code, down, ms):
                check(code in (ctrl, primary) and (code in pressed) != down)
                (pressed.add if down else pressed.remove)(code)
                states.append([ctrl in pressed, primary in pressed])
                with patch.object(self.ui, 'user', Sample()):
                    return original(code, down, ms)

            with patch.object(panel, 'key', forward):
                result = super().chord(ending=ending)
            check(not pressed)
            return result
    return Synchronized


def audit(directory, suite):
    rows = [json.loads(line) for line in (directory/'receipts.jsonl').read_bytes().splitlines()]
    trace = json.loads((directory/'tap.json').read_bytes())
    check(trace['adapter'] == digest(Path(__file__)) and trace['bank'] == BANK)
    items = iter(trace['taps'])
    check(json.loads((directory/'inventory.json').read_bytes())['inventory'] == PACKAGE)
    for row in rows:
        key = row['key']
        if row.get('kind') == 'dependency' or key in suite.HOLD:
            continue
        middle = [True, False] if key in suite.PRIMARY_FIRST else [False, True]
        for index in range(len(row['chord'])):
            sample = next(items)
            check(sample['key'] == key and sample['ending'] == bool(index))
            check(sample['states'] == [[True,False],[True,True],middle,[False,False]])
            if not index:
                check([2,True] in sample['polls'])
    check(next(items, None) is None)
    print('Tap state audit passed', len(trace['taps']))


def main(args):
    check(sys.flags.isolated and sys.dont_write_bytecode)
    suite = baseline()
    mode = args[0]
    check(mode in ('--check','--trial','--subject','--audit'))
    if mode in ('--trial','--subject'):
        start = 2 if mode == '--subject' else 1
        check(args[start+1].lower() == PACKAGE and args[start+2] == SEAL)
    else:
        check(args[-1] == SEAL)
    log = []
    configure = trial.Study.configure

    def install(study, h):
        cases = configure(study, h)
        h.Navigation = callbacks(h.Navigation, study.HOLD, log)
        return cases

    try:
        # Keep the original loader, EXE, reservations, gates and judges. The
        # child must enter through this file so its tap callbacks are paired.
        with patch.object(trial, '__file__', __file__), patch.object(trial.Study, 'configure', install):
            trial.main(args)
    finally:
        if mode == '--subject' and Path(sys.executable).resolve() == trial.HOST:
            write(trial.base.folder(args[1])/'tap.json',
                  dict(adapter=digest(Path(__file__)),bank=BANK,taps=log))
    if mode == '--audit':
        directory = Path(args[1]).resolve(strict=True)
        check(directory == HERE/'evidence/trial' or trial.base.folder(directory) == directory)
        audit(directory, suite)


if __name__ == '__main__':
    main(sys.argv[1:])
