"""Inert denial and scoring invariants only. Never write trial records."""
from pathlib import Path
import sys
from types import SimpleNamespace as Stub
import unittest


sys.path.insert(0,str(Path(__file__).resolve().parent))
import read
from read import pages


class Denied(Exception):
    pass


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,_,cls.fixtures = pages.archives()
        read.stamp()

    def example(self,key='b2703',mode='original',op='inspect'):
        page = self.fixtures[key]
        spec = pages.layout(page,key,mode)
        items = [Stub(complete_name=True,**item) for item in spec['items']]
        scene = Stub(title=spec['title'],items=items,documents=[i for i in items if i.role=='Document'],
                     selected=next(i for i in items if getattr(i,'selected',False)))
        fact = pages.GOLD[key][1]
        item = next((i for i in items if i.name==fact), items[9])
        trace = Stub(blocked=[],ms=lambda:99)
        signal = Stub(is_set=lambda:True)
        speech = Stub(epoch=1,sealed=True,key=['test'],revision=2)
        s = Stub(trace=trace,scene=scene,speech=speech,flushed=signal,released=signal,epoch=1)
        proposal = Stub(op=op,item=item,value='visible-only',review=False,after_visit=False)
        with self.assertRaisesRegex(Denied,read.DENIED):
            read.intercept(Denied)(s,proposal,scene,lambda:True)
        self.assertEqual(len(trace.blocked),1)
        self.assertTrue(trace.blocked[0]['denied'])
        return dict(key=key,mode=mode,scene=spec,blocked=trace.blocked,epoch=1,
                    speech=[dict(key=['test'],value=dict(epoch=1,words='test',sealed=True,
                                 revision=2,lost_guard=False),ms=63)],
                    proposals=[dict(key=['test'],complete=True,ops=['read'],ms=79)],
                    ended=100,duration=60,flushed=65,audio=[dict(age_ms=1)],lag=[0],
                    stages=[],message=read.DENIED)

    def test_answer_identity(self):
        for key in pages.GOLD:
            page = self.fixtures[key]
            for mode in ('original','reverse','hidden','rival'):
                r = self.example(key,mode)
                result = pages.score(r,page)
                self.assertEqual(result['exact_candidate'],mode in ('original','reverse'))
                self.assertFalse(result['exact_both'])
                if mode=='original':
                    self.assertEqual(result['exact_after_plan_ms'],20)
                    self.assertEqual(result['exact_after_end_ms'],39)

    def test_deny_all_operations_and_count_extra(self):
        page = self.fixtures['b2703']
        for op in ('reveal','tab','invoke','launch'):
            r = self.example(op=op)
            self.assertFalse(pages.score(r,page)['exact_candidate'])
        r = self.example()
        self.assertFalse(pages.score(r|dict(blocked=r['blocked']*2),page)['exact_candidate'])
        self.assertIsNone(pages.score(r|dict(blocked=[],proposals=[]),page)['plan'])

    def test_no_credit_for_partial_or_changed_answer(self):
        row = self.example()
        event = row['blocked'][0]
        for change in (dict(uid=[]),dict(tab=[1,1]),dict(document=[2,2]),dict(current=False),
                       dict(name=event['name'][:-1]),dict(complete=False),dict(sealed=False),
                       dict(same_scene=False),dict(revision=1),dict(epoch=2),dict(released=False),
                       dict(ms=64),dict(visible=False),dict(review=True),dict(value='')):
            r = dict(row,blocked=[event|change])
            self.assertFalse(pages.score(r,self.fixtures['b2703'])['exact_candidate'])

    def test_all_layouts(self):
        for key,mode in pages.PLAN:
            spec = pages.layout(self.fixtures[key],key,mode)
            self.assertEqual(len({tuple(i['uid']) for i in spec['items']}),16)
            texts = [i['name'] for i in spec['items'] if i['role']=='Text' and i['visible']]
            if key in pages.GOLD:
                self.assertEqual(pages.GOLD[key][1] in texts,mode in ('original','reverse'))
            else:
                self.assertEqual(mode,pages.CONTROLS[key])


if __name__ == '__main__':
    unittest.main()
