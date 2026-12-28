"""Normalize Chrome background-tab geometry before the frozen comparison.

The first activation of a background document in a new disposable
profile changed the reported scroll range from 6030 to 5974 at the
same offset of 2400. Visit each test document once before the session.
Leave the original catalog, final checks, score and stimulus untouched.
"""
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).parent))
import after_visit as trial
sys.path.pop(0)
read = trial.catalog


def prepared(host):
    from desk_access import Access
    from desk_actions import Action, execute
    access = Access()
    initial = read(host)
    time.sleep(2)

    def valid():
        return (host.window.pid == host.pid and host.window.hwnd == host.hwnd
                and host.window.valid() and trial.position(host.title()) is not None)

    active = 0
    for target in [*range(1,len(initial)),0]:
        trial.require(valid(), 'Fixture focus changed')
        scene = access.snapshot(host.window)
        trial.require(scene.selected and not scene.private and not scene.incomplete
                      and {t.uid for t in scene.tabs} == initial.keys()
                      and all(trial.position(t.name)[:2] == initial[t.uid][:2] for t in scene.tabs)
                      and trial.current(host)[0] == initial[scene.selected.uid][0] == active,
                      'Initial catalog changed')
        item, = (t for t in scene.tabs if initial[t.uid][0] == target)
        result = execute(access, scene, Action('tab', item), valid, valid)
        trial.require(result.verified and result.scene.selected.uid == item.uid,
                      'Preflight selection failed')
        time.sleep(.25)
        trial.require(trial.current(host)[:2] == initial[item.uid][:2], 'Preflight offset changed')
        active = target
    ids = read(host)
    trial.require(initial.keys() == ids.keys()
                  and all(ids[k][:2] == v[:2] for k,v in initial.items()),
                  'Preflight changed document membership')
    time.sleep(.3)
    trial.require(read(host) == ids, 'Catalog still changing')
    return ids


if __name__ == '__main__':
    trial.catalog = prepared
    raise SystemExit(trial.main())
