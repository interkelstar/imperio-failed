"""Raw key state machine. Never store a history of typing."""
import ctypes
from preferences import MODIFIERS,COPILOT,allowed_key,key_name

class Keyboard:
    def __init__(self):
        self.reset()
        self.reserved=None
        self.confirmed=False

    def reset(self):
        self.held=False
        self.modkeys=set()
        self.probe=''
        self.sample=None
        self.repeats=0

    def reserve(self,hwnd,p):
        user=ctypes.windll.user32
        window=ctypes.c_void_p(hwnd)
        wanted=(p.key,p.mods) if p.reserve else None
        if wanted==self.reserved:
            return True
        old=self.reserved
        if old:
            user.UnregisterHotKey(window,42)
        self.reserved=None
        if wanted and not user.RegisterHotKey(window,42,p.mods|0x4000,p.key):
            if old and user.RegisterHotKey(window,42,old[1]|0x4000,old[0]):
                self.reserved=old
            return False
        self.reserved=wanted
        return True

    def feed(self,p,key,down):
        if key==27 and down:
            return 'cancel'
        if key in MODIFIERS:
            (self.modkeys.add if down else self.modkeys.discard)(key)
            return 'modifier'
        mods=0
        for k in self.modkeys:
            mods|=MODIFIERS[k]
        if key==COPILOT and mods in (0,12):
            mods=0
        if self.probe:
            if not key:
                return ''
            if down:
                if self.sample:
                    if key==self.sample[0]:
                        self.repeats+=1
                        return 'repeat'
                    return ''
                if not allowed_key(key,mods):
                    return 'invalid'
                self.sample=(key,mods)
                self.repeats=0
                return 'down'
            if self.sample and self.sample[0]==key:
                if key==COPILOT:
                    self.confirmed=True
                return 'up'
            return ''
        if key==p.cancel and down:
            return 'cancel'
        if key==p.key and self.held:
            if down:
                return 'repeat'
            self.held=False
            return 'release'
        if down and key==p.key and mods==p.mods:
            self.held=True
            return 'press'
        return 'other' if down else ''
