"""Passive installed .29 visit probes. Analyse the saved frames only after teardown."""
from functools import wraps
import sys
from time import perf_counter_ns
from unittest.mock import patch

from checkpoints import Checkpoints, differences, operation


class Visits(Checkpoints):
    def __init__(self):
        super().__init__()
        self.stages = []
        self.choices = []

    def report(self, event, data):
        if event == 'plan':
            # Order.__str__ can include an argument. Keep only the allowlisted verb.
            data = [order.partition(' ')[0] for order in data]
        super().report(event, data)

    def attach(self, stack, record):
        import desk_actions as actions
        import desk_session as session
        super().attach(stack, record)
        for name in ('_check_travel', '_question_after_selection', '_after_visit', '_visit_probe'):
            self.wrap(stack, session.Session, name)
        for name, pos in (('recheck_departure', (1,)), ('recheck_provider', ()),
                          ('same_content', (0, 1)), ('require_evidence', (0,))):
            self.wrap(stack, actions, name, pos)
        self.wrap(stack, session, 'execute', (1,))
        self.wrap(stack, session, 'confirm_reference', (2,))
        self.wrap(stack, session, 'tail_conflict')
        self.wrap(stack, session, 'visit_position')
        self.watch(stack, session.VisitProbe, 'prepare', 'probe_prepare')
        self.watch(stack, session.VisitProbe, 'read', 'probe_read')

        visit = session.Session._visit_strip
        ground = session.ground

        @wraps(visit)
        def entering(instance, first_tab, scene, commands, completed, bound, interrupted,
                     current, memory, previous=None):
            # Do not call current(), run extra UIA work or evaluate any model here.
            event = self.mark('inputs')
            try:
                origin, target, request = first_tab
                event.update(caller=sys._getframe(1).f_lineno, origin=self.token(origin),
                             scene=self.token(scene), previous=self.token(previous),
                             revision=bound.revision, turn=bound.turn, epoch=bound.epoch,
                             alternate=bool(bound.alternate), quoted=bound.quoted,
                             lost=bound.lost_guard, revised=bound.revised,
                             first_unchanged=bool(completed and commands and completed[0] == commands[0]))
                if sys._getframe(1).f_code.co_name == 'check_visit':
                    event['decision_site'] = sys._getframe(2).f_lineno
                if event['scene'] is not None and event['origin'] is not None:
                    self.stages.append((event, target, request, bound, instance.anchor,
                                        instance.arrival, frozenset(instance.memory.departed)))
            except Exception:
                event['probe_error'] = True
            return visit(instance, first_tab, scene, commands, completed, bound, interrupted,
                         current, memory, previous)

        @wraps(ground)
        def resolving(*args, **kwargs):
            event = self.mark('ground')
            try:
                event.update(caller=sys._getframe(1).f_lineno, step=kwargs.get('index', 0),
                             order=operation(args[4].op), scene=self.token(args[5]))
            except Exception:
                event['probe_error'] = True
            try:
                action = ground(*args, **kwargs)
            except BaseException as exc:
                event['exception'] = type(exc).__name__
                raise
            finally:
                event['end'] = perf_counter_ns()
            if event.get('scene') is not None:
                self.choices.append((event, action))
            return action

        stack.enter_context(patch.object(session.Session, '_visit_strip', entering))
        stack.enter_context(patch.object(session, 'ground', resolving))

    def analyse(self):
        import desk_session as s
        scenes = {idx:scene for idx, scene in self.scenes.values()}
        prior = {}
        for event, action in self.choices:
            scene = scenes[event['scene']]
            event.update(action=operation(action.op), bound_to_doc=action.item in scene.documents,
                         tab_index=next((i for i,t in enumerate(scene.tabs) if t == action.item), None))
            earlier = prior.get(event['order'])
            if earlier:
                event.update(same_action=action == earlier,
                             item_changes=differences([earlier.item], [action.item]))
            prior[event['order']] = action
        for event, target, request, bound, anchor, arrival, departed in self.stages:
            scene, origin = scenes[event['scene']], scenes[event['origin']]
            receipt = arrival and arrival[1]
            doc = next(iter(scene.documents), None)
            old = scenes.get(event['previous'])
            event.update(same_input=request.same_input(bound), prefix=bound.words.startswith(request.words),
                         same_epoch=request.epoch == bound.epoch, same_turn=request.turn == bound.turn,
                         frozen=bool(s.freeze(bound.words)), same_window=scene.window == origin.window,
                         target_selected=bool(scene.selected and scene.selected.uid == target.uid),
                         anchored=bool(doc and anchor == (scene.window, target.uid, doc.uid)),
                         departed=bool(doc and doc.uid in departed),
                         named_input=bool(receipt and receipt[0].same_input(bound)),
                         caption=bool(doc and doc.name and doc.complete_name and doc.name in scene.title
                                      and scene.selected and s.caption_frame(scene.selected.name, doc.name)))
            for key, test in (
                ('same_strip', lambda: s.strip_signature(scene) == s.strip_signature(origin)),
                ('same_evidence', lambda: bool(arrival and arrival[0] == s.evidence_set(scene))),
                ('same_old_name', lambda: bool(receipt and receipt[1][0] == s.Session._named_source(scene)[0])),
                ('same_frame', lambda: bool(receipt and receipt[1][1] == s.Session._named_source(scene)[1])),
                ('previous_receipt', lambda: old is None or bool(receipt and s.Session._named_source(old) == receipt[1])),
            ):
                try:
                    event[key] = test()
                except s.Refused:
                    event[key] = 'refused'

    def export(self, t0):
        # The original call graph is restored before the immutable comparisons.
        error = None
        try:
            self.analyse()
        except Exception as exc:
            error = type(exc).__name__
        finally:
            self.stages.clear()
            self.choices.clear()
        result = super().export(t0)
        if error:
            result['analysis_error'] = error
        return result
