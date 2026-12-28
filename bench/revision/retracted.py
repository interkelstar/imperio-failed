"""A final named visit cannot inherit the identity of a withdrawn destination."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).parent))
from threats import WIN, page
from desk_access import Scene
from desk_actions import Action, Order, Result, TabAnnotationChanged
from desk_session import Proposal, Session


def scene(labels, selected=0):
    original=page(selected)
    tabs=tuple(replace(t,name=name) for name,t in zip(labels,original.tabs,strict=True))
    return Scene(WIN,labels[selected],(*tabs,*original.documents),0.)


class Retraction(unittest.TestCase):
    def trial(self, reply, *, retry=False, changed=False, tabs=('Лес','Город','Море')):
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
                patch('desk_session.reported',return_value=False), \
                patch('desk_session.annotation_changed',return_value=False), \
                patch('desk_session.corroborate',return_value=True), \
                patch.object(s,'_submit',side_effect=reread),patch.object(s,'_apply',side_effect=submit):
            s._decide()
        return s,visits,prompts,attempts

    def test_target_agreement_in_reversed_order(self):
        session,visits,prompts,_=self.trial('1')
        self.assertEqual(visits,[(2,)])
        self.assertEqual(session.outcome,'done')
        self.assertEqual(len(prompts),1)
        self.assertLess(prompts[0].index('"Море"'),prompts[0].index('"Город"'))

    def test_disagreement_does_not_redirect(self):
        for ans in ('2','3','0','','A','01','-1','4'):
            with self.subTest(ans=ans):
                session,visits,_,attempts=self.trial(ans)
                self.assertEqual((session.outcome,visits,attempts),('error',[],[]))

    def test_revocation_at_last_token(self):
        _,visits,_,attempts=self.trial('1',changed=True)
        self.assertEqual((visits,attempts),([],[]))

    def test_ambiguous_titles_stop_the_visit(self):
        s,_,prompts,attempts=self.trial('1',tabs=('Лес','Море','Море'))
        self.assertEqual((prompts,attempts,s.outcome),([],[],'error'))

    def test_browser_annotation_cannot_inherit_the_first_vote(self):
        s,visits,prompts,attempts=self.trial(('1','2'),retry=True)
        self.assertEqual((visits,len(prompts),attempts),([],2,[(2,)]))
        self.assertNotEqual(*prompts)
        self.assertEqual(s.outcome,'error')


if __name__=='__main__':
    unittest.main()
