"""Imperio independent checks. No windows, audio, user input, or I/O."""
from next_core import Session
from next_intent import read, Action
import time
class Neutral:
    worker=None
def check(seq):
    s=Session(None, Neutral())
    for heard in seq:
        s._publish(heard)
        # Compare stable parses only. No waiting on a live session.
        print(heard,'=>', [(v.op,v.target) for v in s.draft.steps], 'brake',s.draft.brake, 'unclear',s.draft.unclear)
check(['не открывай вкладку','не открывай вкладку теперь чуть ниже','теперь чуть ниже'])
check(['покажи что там ниже','чуть ниже','чуть-чуть ниже','листай вниз','листы вниз нет вверх','листай вниз нет вверх'])
s=Session(None, Neutral())
s._publish('листай вниз')
time.sleep(.17)
print('MOTION at stable: ',s._next())
s.release()
s.final.set()
print('MOTION on release: ',s._next())
s=Session(None, Neutral())
s._publish('чуть ниже')
s.release()
s.final.set()
print('NUDGE on release: ',s._next())
s=Session(None, Neutral())
s._publish('открой новую вкладку')
s.check=(s.generation,s.history,s.draft.steps[0],False)
print('TAB on confirmed, before grace: ',s._next())
time.sleep(.68)
print('TAB on confirmed, after grace: ',s._next())
