"""Observe make/break without hooks, injection or input suppression."""
import ctypes as c
from ctypes import wintypes as w
from PySide6.QtCore import QAbstractNativeEventFilter

user = c.windll.user32
user.GetForegroundWindow.restype = w.HWND

class Device(c.Structure):
    _fields_ = [('page',w.WORD),('usage',w.WORD),('flags',w.DWORD),('target',w.HWND)]

class Input(QAbstractNativeEventFilter):
    def __init__(self, window, handler):
        super().__init__()
        self.handler = handler
        devices = (Device*2)(Device(1,6,256,window),Device(1,2,256,window))
        if not user.RegisterRawInputDevices(devices,2,c.sizeof(Device)):
            raise c.WinError()

    def nativeEventFilter(self, kind, message):
        msg = w.MSG.from_address(int(message))
        if msg.message == 0xff:
            data = c.create_string_buffer(128)
            size = w.UINT(128)
            n = user.GetRawInputData(w.HANDLE(msg.lParam),0x10000003,data,c.byref(size),24)
            if 40 <= n <= 128:
                device = c.c_uint.from_buffer(data).value
                word = lambda i: c.c_ushort.from_buffer(data,i).value
                if device == 1:
                    self.handler(word(30),not (word(26)&1))
                elif device == 0 and word(28)&0x7d5:
                    self.handler(0,True)
        return False,0
