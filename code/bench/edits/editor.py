"""A shadow goal editor. No scene, title, controller or device access."""
from dataclasses import dataclass
import json

from desk_intent import choices

INSTRUCTION = """Maintain outstanding goals as a Russian speaker controls their computer. You receive a verified effect, prior speech, and its latest transcript, which can extend or replace the earlier transcript. Return only edits still needed, in execution order. Ignore superseded words, withdrawn goals, future possibilities, quoted commands, comments and explanations. Never repeat or undo an already verified effect. An explicit correction can require a different destination, with a further request for information on that destination.
Each edit consists of a tool name and a verbatim contiguous phrase copied from the latest transcript. For navigation use only the words that identify the intended destination. For a lookup copy the remaining question. Use no other text. Return an empty list for uncertainty, missing or unsupported requests.
Tools: SelectTab (a different existing browser tab), Read (retrieve specific evidence), Scroll, ActivateWindow, Launch, SearchSettings, SelectItem, ActivateControl, Other.
"""
TOOLS = ('SelectTab','Read','Scroll','ActivateWindow','Launch','SearchSettings',
         'SelectItem','ActivateControl','Other')


@dataclass(frozen=True)
class Edit:
    tool: str
    phrase: str
    start: int
    end: int


@dataclass(frozen=True)
class Ledger:
    heard: str
    verified: tuple
    pending: tuple = ()

    def project(self, engine, words, current):
        # The previous source text is transient. A request never includes
        # an observed title or facts from a screen.
        if not current():
            raise InterruptedError
        tokens = words.split()
        if not 1 <= len(tokens) <= 48:
            return ()
        spans = dict.fromkeys(' '.join(tokens[i:j]).strip(' ,.!?…:—')
                              for i in range(len(tokens))
                              for j in range(i+1,min(i+10,len(tokens))+1))
        allowed = {p:None for p in spans if p and p in words and len(p)<=100
                   and not any(c in p for c in '"\\\r\n|<>')}
        if not allowed:
            return ()
        data = dict(earlier=self.heard, verified=self.verified,
                    pending=[(x.tool,x.phrase) for x in self.pending], latest=words)
        grammar = (r'root ::= "]" | edit ("," " "? edit){0,3} "]"'+'\n'+
                   r'edit ::= "[\"" tool "\"," " "? "\"" span "\"]"'+'\n'+
                   'tool ::= '+choices(TOOLS)+'\nspan ::= '+choices(allowed))
        prompt = INSTRUCTION+json.dumps(data,ensure_ascii=False)+'\nEdits:'
        response = engine.ask(prompt,128,prefix='[',grammar=grammar,current=current,slot=1)
        if not current():
            raise InterruptedError
        try:
            edits = json.loads(response)
        except ValueError:
            return ()
        if type(edits) is not list or len(edits)>4:
            return ()
        result = []
        for pair in edits:
            if type(pair) is not list or len(pair)!=2 or not all(type(v) is str for v in pair):
                return ()
            tool, phrase = pair
            if tool not in TOOLS or phrase not in allowed or words.count(phrase)!=1:
                return ()
            start = words.index(phrase)
            end = start+len(phrase)
            if any(start<x.end and end>x.start for x in result):
                return ()
            result.append(Edit(tool,phrase,start,end))
        return tuple(result)
