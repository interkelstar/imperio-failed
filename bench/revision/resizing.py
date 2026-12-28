"""Continuation after a positional visit. Keep semantic operands pinned."""
from dataclasses import replace
from unittest.mock import Mock, patch
from pathlib import Path
import sys
import unittest

from desk_actions import Order, Result
from desk_session import Proposal, Session, Speech
sys.path.append(str(Path(__file__).parent))
from threats import WIN, page, Item


def visit(change='', first='next'):
    s = Session(WIN, None, lambda: (Mock(),None))
    s.scene = page(0)
    s.tabs = Mock()
    s.tabs.match.return_value = s.scene.tabs[1]
    old = Speech(1,'Перейди на соседнюю вкладку')
    s.speech = Speech(2,old.words+' и')
    s.draft = Proposal(s.speech,(Order(first),),Proposal(old,(Order(first),)))
    actions = []
    destination = page(1)
    body = Item((51,), 'Text','Some content',(70,150,590,350),True,True,frozenset())
    arrival = replace(destination,items=(*destination.items,body))
    name = 'Обновлённое имя'
    a,b,c,doc = destination.items
    b = replace(b,name=name)
    doc = replace(doc,name=name,view=24.)
    if change == 'document':
        doc = replace(doc,uid=(991,))
    if change == 'content':
        body = replace(body,name='Other')
    if change == 'competitor':
        a = replace(a,name='New tab')
    if change == 'reorder':
        c,b = replace(b,box=c.box),replace(c,box=b.box)
    if change == 'incomplete':
        b = replace(b,complete_name=False)
    if change == 'no document':
        arrival = replace(arrival,items=arrival.tabs)
    settled = replace(destination,title=name if change!='caption' else 'Other',
                      private=change=='private',items=(a,b,c,doc,body))

    def apply(action, before, valid):
        assert valid()
        actions.append((action.op,action.value))
        if action.op=='tab':
            assert action.item.uid==destination.selected.uid
            s.scene=arrival
        else:
            assert before.scrollable.uid==doc.uid and before.selected.uid==(1,)
        return Result(s.scene)

    def report(event, data):
        if event=='observed' and len(actions)==1:
            s.scene=settled
            s._publish(old.words+' и прокрути ниже',True,0)
            s.draft=Proposal(s.speech,(Order(first),Order('down')))
            s.release()
            s.flushed.set()

    def goal(*args):
        if change=='again':
            s.scene=replace(settled,items=(a,replace(b,name='Changed twice'),c,doc,body))
        return 'partial'

    s._apply,s.report=apply,report
    with patch('desk_session.visit_goal', side_effect=goal):
        s.wake.set()
        s._decide()
    return s.outcome,actions


class Resize(unittest.TestCase):
    def test_same_document_continuation(self):
        self.assertEqual(visit(),('done',[('tab',''),('down','source-check')]))

    def test_changes_revoke_motion(self):
        for change in ('document','content','competitor','reorder','incomplete','private',
                       'again','no document','caption'):
            with self.subTest(change=change):
                self.assertEqual(visit(change),('error',[('tab','')]))

    def test_title_bound_choice_never_retargets(self):
        self.assertEqual(visit(first='tab'),('error',[('tab','')]))


if __name__=='__main__':
    unittest.main()
