"""Read-only UIA context for the isolated Next browser.

The Alpha image path imports win32ui. Its native initialization can race
CPython's cyclic collector on another thread. Never load it from Next.
"""
import comtypes.client as client

from focus import foreground, owner


U = client.GetModule('UIAutomationCore.dll')


class View:
    """Create and release on the calling thread, inside its COM apartment."""

    def __init__(self, hwnd):
        self.hwnd = hwnd
        self.pid = owner(hwnd)
        self.api = client.CreateObject(U.CUIAutomation, interface=U.IUIAutomation)
        self.cache = self.api.CreateCacheRequest()
        # Names are read only after filtering password and offscreen elements.
        for key in ('ControlType', 'IsPassword', 'IsOffscreen', 'BoundingRectangle',
                    'SelectionItemIsSelected', 'RuntimeId', 'ScrollVerticalScrollPercent',
                    'ScrollVerticallyScrollable'):
            self.cache.AddProperty(getattr(U, 'UIA_' + key + 'PropertyId'))

    def valid(self):
        return foreground(self.hwnd, self.pid)
