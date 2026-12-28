"""Read-only view equivalent to the original Next browser test oracle.

Use only the shared UIA type library and cache. Avoid the subject's snapshots,
ranking and action verification, and the development browser's CDP support.
"""
from typing import NamedTuple


class State(NamedTuple):
    selected: int
    count: int
    percent: float | None
    visible: tuple[str, ...]


def oracle(window):
    """Synthetic checks only. UIA selection, visible text."""
    from next_uia import View, U
    if not window.focused():
        raise RuntimeError('Focus changed')
    view = View(window.hwnd)
    if view.pid != window.pid or not view.valid():
        raise RuntimeError('Focus changed')
    api = view.api
    root = api.ElementFromHandle(window.hwnd)
    conditions = [api.CreatePropertyCondition(U.UIA_ControlTypePropertyId, role)
                  for role in (U.UIA_TabItemControlTypeId, U.UIA_DocumentControlTypeId,
                               U.UIA_TextControlTypeId)]
    condition = api.CreateOrCondition(api.CreateOrCondition(*conditions[:2]), conditions[2])
    rows = root.FindAllBuildCache(U.TreeScope_Descendants, condition, view.cache)
    tabs, docs, texts = [], [], []
    for i in range(rows.Length):
        row = rows.GetElement(i)
        if row.CachedIsOffscreen or row.CachedIsPassword:
            continue
        box = row.CachedBoundingRectangle
        if box.right <= box.left or box.bottom <= box.top:
            continue
        if row.CachedControlType == U.UIA_TabItemControlTypeId:
            tabs.append(((box.left, box.top, box.right, box.bottom),
                         bool(row.GetCachedPropertyValue(U.UIA_SelectionItemIsSelectedPropertyId))))
        elif row.CachedControlType == U.UIA_DocumentControlTypeId:
            value = (row.GetCachedPropertyValue(U.UIA_ScrollVerticalScrollPercentPropertyId)
                     if row.GetCachedPropertyValue(U.UIA_ScrollVerticallyScrollablePropertyId)
                     else None)
            docs.append((box, value))
        else:
            texts.append((box, row))
    top = min((rect[1] for rect, _ in tabs), default=0)
    tabs = sorted({item for item in tabs if abs(item[0][1] - top) <= 5})
    selected = [i for i, (_, chosen) in enumerate(tabs) if chosen]
    if len(selected) != 1 or not window.focused():
        raise RuntimeError('Inconclusive independent check')
    percent, visible = None, []
    if docs:
        document, percent = max(docs, key=lambda pair: pair[0].bottom-pair[0].top)
        for box, row in texts:
            if (document.top <= (box.top+box.bottom)/2 <= document.bottom and
                    document.left <= (box.left+box.right)/2 <= document.right):
                name = ' '.join((row.CurrentName or '').split())
                if name:
                    visible.append(name)
    if not window.focused():
        raise RuntimeError('Focus changed')
    return State(selected[0], len(tabs), percent, tuple(visible))
