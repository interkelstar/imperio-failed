"""Window-scoped UIA snapshots. Use a worker COM apartment per agent."""
import ctypes as c
from focus import foreground
import io
import comtypes.client as client
import pywin32_bootstrap
import win32gui, win32ui, win32process
from PIL import Image

U = client.GetModule('UIAutomationCore.dll')
roles = {getattr(U,n):n[4:-13] for n in dir(U) if n.startswith('UIA_') and n.endswith('ControlTypeId')}
patterns = ('Toggle','SelectionItem','Invoke','ExpandCollapse','Value','Scroll','RangeValue')

def get_pattern(element,name):
    base = element.GetCurrentPattern(getattr(U,'UIA_'+name+'PatternId'))
    return base.QueryInterface(getattr(U,'IUIAutomation'+name+'Pattern'))

class View:
    def __init__(self,hwnd):
        self.hwnd=hwnd
        self.pid=win32process.GetWindowThreadProcessId(hwnd)[1]
        self.api=client.CreateObject(U.CUIAutomation,interface=U.IUIAutomation)
        self.walk=self.api.ControlViewWalker
        self.cache=self.api.CreateCacheRequest()
        # One provider round trip per node. Read names separately so password
        # fields and offscreen controls never contribute text to this cache.
        for key in ('ControlType','IsPassword','IsOffscreen','IsEnabled','BoundingRectangle',
                    'SelectionItemIsSelected','ToggleToggleState','ScrollVerticalScrollPercent',
                    'ScrollVerticallyScrollable','RuntimeId',
                    *('Is'+p+'PatternAvailable' for p in patterns)):
            self.cache.AddProperty(getattr(U,'UIA_'+key+'PropertyId'))

    def valid(self):
        return foreground(self.hwnd,self.pid)

    def snapshot(self):
        if not self.valid():
            raise RuntimeError('Focus changed')
        self.refs={}
        rows=[]
        self.private=False
        seen=0
        def visit(el,depth,parent):
            nonlocal seen
            seen+=1
            if el.CachedIsPassword:
                self.private=True
                return
            role=roles.get(el.CachedControlType,'Control')
            if not el.CachedIsOffscreen:
                name=(el.CurrentName or '').strip()[:100]
                rect=el.CachedBoundingRectangle
                box=[rect.left,rect.top,rect.right,rect.bottom]
                ops=[p for p in patterns if el.GetCachedPropertyValue(
                    getattr(U,'UIA_Is'+p+'PatternAvailablePropertyId'))]
                if name or ops:
                    idx=len(rows)+1
                    state=dict(id=idx,parent=parent,role=role,name=name,box=box,
                               enabled=bool(el.CachedIsEnabled),ops=ops)
                    if 'Toggle' in ops:
                        state['on']=int(el.GetCachedPropertyValue(U.UIA_ToggleToggleStatePropertyId))
                    if 'SelectionItem' in ops:
                        state['selected']=bool(el.GetCachedPropertyValue(U.UIA_SelectionItemIsSelectedPropertyId))
                    if 'Scroll' in ops and el.GetCachedPropertyValue(U.UIA_ScrollVerticallyScrollablePropertyId):
                        state['scroll']=round(float(el.GetCachedPropertyValue(U.UIA_ScrollVerticalScrollPercentPropertyId)),3)
                    if ops and role in ('Document','List','DataGrid','TabItem','ListItem','Edit','Button'):
                        state['runtime']=tuple(el.GetCachedPropertyValue(U.UIA_RuntimeIdPropertyId) or ())
                    rows.append(state)
                    self.refs[idx]=el
                    parent=idx
            if depth>=14:
                self.private=True
                return
            child=self.walk.GetFirstChildElementBuildCache(el,self.cache)
            count=0
            while child and seen<140:
                # Reserve room for siblings of large lists. An incomplete
                # traversal must never authorize image capture.
                if role in ('List','Tree','DataGrid') and count>=16:
                    self.private=True
                    break
                visit(child,depth+1,parent)
                count+=1
                child=self.walk.GetNextSiblingElementBuildCache(child,self.cache)
        visit(self.api.ElementFromHandleBuildCache(self.hwnd,self.cache),0,0)
        if seen>=140:
            self.private=True
        return rows

    def act(self,row):
        op=next((x for x in ('Toggle','SelectionItem','Invoke') if x in row['ops']),None)
        if not op or not row['enabled'] or not row['name']:
            raise ValueError('Unsupported action')
        obj=get_pattern(self.refs[row['id']],op)
        if not self.valid():
            raise RuntimeError('Focus changed')
        getattr(obj,'Select' if op=='SelectionItem' else op)()

    def image(self):
        if self.private or not self.valid():
            raise ValueError('Capture unavailable')
        x,y,r,b=win32gui.GetWindowRect(self.hwnd)
        w,h=r-x,b-y
        if not 0<w*h<=16000000:
            raise ValueError('Invalid window bounds')
        dc=win32gui.GetWindowDC(self.hwnd)
        source=win32ui.CreateDCFromHandle(dc)
        target=source.CreateCompatibleDC()
        bitmap=win32ui.CreateBitmap()
        try:
            bitmap.CreateCompatibleBitmap(source,w,h)
            target.SelectObject(bitmap)
            if not c.windll.user32.PrintWindow(c.c_void_p(self.hwnd),c.c_void_p(target.GetSafeHdc()),2):
                raise ValueError('Capture failed')
            img=Image.frombuffer('RGB',(w,h),bitmap.GetBitmapBits(True),'raw','BGRX',0,1)
            img.thumbnail((960,720))
            buf=io.BytesIO()
            img.save(buf,format='PNG')
            return buf.getvalue()
        finally:
            target.DeleteDC()
            source.DeleteDC()
            win32gui.ReleaseDC(self.hwnd,dc)
            win32gui.DeleteObject(bitmap.GetHandle())
