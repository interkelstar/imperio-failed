"""A final named visit cannot inherit the identity of a withdrawn destination."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
import numpy as np

sys.path.insert(0,str(Path(__file__).parent))
from threats import WIN, page, followup
from desk_access import Scene, Refused
from desk_actions import Action, Order, Result, TabAnnotationChanged
from desk_session import Proposal, Session
from desk_match import tail_conflict


def scene(labels, selected=0):
    original=page(selected)
    tabs=tuple(replace(t,name=name) for name,t in zip(labels,original.tabs,strict=True))
    return Scene(WIN,labels[selected],(*tabs,*original.documents),0.)


class Retraction(unittest.TestCase):
    @staticmethod
    def scores(first, second):
        def features(value):
            return [(np.eye(3), ()), (np.asarray(value), ())]
        model = Mock()
        model.comparison.features.side_effect = features(first)
        model.features.side_effect = features(second)
        return model

    def test_only_a_strong_contradiction_can_veto(self):
        tabs = page(0).tabs
        for first, second, veto in (
                (1, 1, True), (2, 2, False), (1, 2, False), (0, 0, True)):
            model = self.scores([np.eye(3)[first]],[np.eye(3)[second]])
            self.assertEqual(tail_conflict(model,['sample'],tabs,tabs[2],lambda:True),veto)

    def test_freshness_and_completeness_between_encoders(self):
        tabs = page(0).tabs
        model = self.scores([[0.,0.,1.]],[[0.,0.,1.]])
        with self.assertRaises(InterruptedError):
            tail_conflict(model,['sample'],tabs,tabs[2],lambda: model.comparison.features.call_count < 2)
        model.features.assert_not_called()
        for docs in ((np.eye(3),None),(np.full((3,3),float('nan')),())):
            model = self.scores([[0.,0.,1.]],[[0.,0.,1.]])
            model.comparison.features.side_effect = [docs,(np.eye(3)[2:],())]
            self.assertTrue(tail_conflict(model,['sample'],tabs,tabs[2],lambda:True))
            model.features.assert_not_called()

    def test_alternate_reading_can_only_veto(self):
        s=Session(WIN,None,lambda:(Mock(),Mock()))
        s._publish('Earlier reading',True,0,refinement='Another reading')
        self.assertTrue(s.speech.alternate)
        with patch('desk_session.tail_conflict',side_effect=[False,True]), \
                patch('desk_session.confirm_reference') as check, self.assertRaises(Refused):
            s._confirm_visit(s.speech,page(0),page(0).tabs[2],lambda:True)
        check.assert_called_once()

    def test_controller_cannot_skip_a_dispute(self):
        for kind in ('alternative', 'reduced', 'movement'):
            with self.subTest(kind=kind):
                engine = Mock()
                engine.ask.return_value = 'B'
                session = Session(WIN, None, lambda: (engine, None))
                initial = session.scene = page(0)
                if kind == 'alternative':
                    session._publish('Покажи Город', True, 0, refinement='Покажи Море')
                    self.assertTrue(session.speech.alternate)
                    plan = ('tab',)
                elif kind == 'reduced':
                    session._publish('Покажи Город, точнее Море', True, 0)
                    plan = ('tab','tab')
                else:
                    session._publish('Город, нет, Море и прокрути вниз', True, 0)
                    plan = ('tab','down')
                session.draft = Proposal(session.speech, tuple(map(Order,plan)))
                session.release()
                session.flushed.set()
                with patch('desk_session.ground', return_value=Action('tab',initial.tabs[1])), \
                        patch('desk_session.corroborate', return_value=True) as confirm, \
                        patch('desk_session.reported',return_value=False), \
                        patch.object(session,'_confirm_visit',side_effect=Refused('conflict')) as veto, \
                        patch.object(session,'_apply',side_effect=Refused('too late')) as submit:
                    session._decide()
                submit.assert_not_called()
                veto.assert_called_once()
                if kind == 'reduced':
                    self.assertTrue(confirm.call_args.kwargs['replaced'])
                self.assertEqual(session.outcome,'error')

    def test_executed_tab_does_not_confirm_a_correction(self):
        from desk_ground import ground
        def rebind(engine, retrieval, current, words, order, before, memory, **kwargs):
            if order.op=='tab':
                return Action('tab',before.tabs[1])
            return ground(engine,retrieval,current,words,order,before,memory,**kwargs)
        with patch('desk_session.ground',side_effect=rebind), \
                patch('desk_session.tail_conflict',return_value=True) as veto:
            effects,outcome = followup(interrupted=True)
        self.assertEqual((effects,outcome),([('tab',1)],'error'))
        veto.assert_called_once()

    def trial(self, reply, *, retry=False, changed=False, pending=False, tabs=('Лес','Город','Море')):
        engine=Mock()
        s=Session(WIN,None,lambda:(engine,None))
        s.scene=scene(tabs)
        s._publish('Покажи одну из страниц, нет, я ошибся, лучше ту, что про море',True,0)
        s.draft=Proposal(s.speech,(Order('tab'),))
        s.release()
        s.flushed.set()
        visits=[]
        prompts=[]
        attempts=[]
        def ask(prompt, *args, **kwargs):
            prompts.append(prompt)
            self.assertTrue(kwargs['current']())
            if changed:
                s.cancel()
            return reply[len(prompts)-1] if retry else reply
        engine.ask.side_effect=ask
        def submit(action, before, valid):
            self.assertTrue(valid())
            attempts.append(action.item.uid)
            if retry and len(attempts)==1:
                raise TabAnnotationChanged()
            visits.append(action.item.uid)
            s.scene=scene(tabs,2)
            return Result(s.scene)
        def reread(work, current, *args):
            self.assertTrue(current())
            return Result(scene((tabs[0]+' updated',*tabs[1:])),changed=False)
        with patch('desk_session.ground',return_value=Action('tab',s.scene.tabs[2])), \
                patch('desk_session.tail_conflict',return_value=False), \
                patch('desk_session.reported',return_value=False), \
                patch('desk_session.visit_question',return_value=pending) as question, \
                patch('desk_session.annotation_changed',return_value=False), \
                patch('desk_session.corroborate',return_value=True), \
                patch.object(s,'_submit',side_effect=reread),patch.object(s,'_apply',side_effect=submit):
            s._decide()
            if visits:
                question.assert_called_once()
        return s,visits,prompts,attempts

    def test_corrected_destination_does_not_fulfill_a_pending_question(self):
        session,visits,prompts,_=self.trial('3',pending=True)
        self.assertEqual(visits,[(2,)])
        self.assertEqual(session.outcome,'error')
        self.assertEqual(len(prompts),1)

    def test_target_agreement_in_reversed_order(self):
        session,visits,prompts,_=self.trial('3')
        self.assertEqual(visits,[(2,)])
        self.assertEqual(session.outcome,'done')
        self.assertEqual(len(prompts),1)
        self.assertLess(prompts[0].index('"Море"'),prompts[0].index('"Город"'))
        self.assertIn('"3": {"name": "Море"',prompts[0])

    def test_reverse_catalog_keeps_the_physical_index_and_history(self):
        from desk_ground import Memory, reversed_strip
        import json
        tabs = page(1).tabs
        memory = Memory(origin=tabs[2].uid, tabs=(tabs[2].uid, tabs[0].uid))
        data=json.loads(reversed_strip(tabs,memory))
        self.assertEqual(list(data), ['3','2','1'])
        for i,row in enumerate(tabs,1):
            self.assertEqual(data[str(i)],dict(name=row.name,active=i==2,initial=i==3,previous=i==1))

    def test_disagreement_does_not_redirect(self):
        for ans in ('2','1','0','','A','01','-1','4'):
            with self.subTest(ans=ans):
                session,visits,_,attempts=self.trial(ans)
                self.assertEqual((session.outcome,visits,attempts),('error',[],[]))

    def test_revocation_at_last_token(self):
        _,visits,_,attempts=self.trial('1',changed=True)
        self.assertEqual((visits,attempts),([],[]))

    def test_ambiguous_titles_stop_the_visit(self):
        s,_,prompts,attempts=self.trial('3',tabs=('Лес','Море','Море'))
        self.assertEqual((prompts,attempts,s.outcome),([],[],'error'))

    def test_browser_annotation_cannot_inherit_the_first_vote(self):
        s,visits,prompts,attempts=self.trial(('3','2'),retry=True)
        self.assertEqual((visits,len(prompts),attempts),([],2,[(2,)]))
        self.assertNotEqual(*prompts)
        self.assertEqual(s.outcome,'error')


if __name__=='__main__':
    unittest.main()
