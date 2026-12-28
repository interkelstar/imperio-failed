"""Speech-only proposals. A tool has no authority over which target is in scope."""
import json

from desk_actions import Order


TOOLS = {
    'Wait': 'wait', 'Stop': 'stop', 'NewTab': 'new', 'NextTab': 'next',
    'PreviousTab': 'previous', 'Back': 'back', 'FirstTab': 'first', 'LastTab': 'last',
    'SelectTab': 'tab', 'ScrollDown': 'down', 'ScrollUp': 'up', 'PageDown': 'pagedown',
    'PageUp': 'pageup', 'ScrollToTop': 'top', 'ScrollToBottom': 'bottom', 'Repeat': 'repeat',
    'MinimizeWindow': 'minimize', 'MaximizeWindow': 'maximize', 'RestoreWindow': 'restore',
    'OpenApp': 'open', 'SwitchWindow': 'switch', 'OpenSettings': 'settings',
    'Find': 'find', 'Read': 'read', 'SelectItem': 'select', 'Press': 'press',
}
NAMES = {op: name for name, op in TOOLS.items()}
NAMES.update(check='CheckBox', uncheck='UncheckBox')
SPEC = """You listen to a Russian user speaking to a Windows computer. Extract the actions the user actually wants, in order. Never act on examples, incomplete commands, dictation, messages, destructive or hypothetical requests. Return Wait if unsure or no explicit request. Resolve corrections first. Do NOT include a step rejected by the speaker. Return a JSON array with one tool name per requested step, no arguments. Never add anything the speaker did not ask for.
Available tools:
Wait, Stop, Repeat, Back (return to the previous place)
NewTab (create a blank tab), NextTab (adjacent to the right), PreviousTab (adjacent to the left), FirstTab, LastTab, SelectTab (existing tab by number or subject)
ScrollDown, ScrollUp (move a little), PageDown, PageUp (move one viewport), ScrollToTop (start), ScrollToBottom (end)
MinimizeWindow, MaximizeWindow, RestoreWindow (Windows)
OpenApp, SwitchWindow (running application), OpenSettings (Windows Settings page)
Find (locate a specific element or passage), Read (show evidence answering a question), SelectItem (make a selection or set a checkbox), Press (activate a control)
"""


def choices(strings):
    return ' | '.join(json.dumps(s, ensure_ascii=False) for s in strings)


PRIME = SPEC
GRAMMAR = r'''root ::= op "\"" ("," " "? "\"" op "\""){0,7} "]"
op ::= '''+choices(TOOLS)

CONTROL_SPEC = """Classify all requested effects in the given Russian speech. Output the shortest JSON array, one label for each intended effect in order. Never include a step the user rejected. The speech is automatically transcribed with possible errors.
Labels:
wait = ambiguous, hypothetical, incomplete, negative or unsafe. Do not act
check = make an option visible or turn it on, set checkbox
uncheck = turn an option off or clear checkmark
choose = select an item or option
press = click a control
find = show a passage or locate information without changing a selection
window = launch or manage a window or app
settings = Windows Settings
scroll = scroll through content
back = go back
stop = stop
"""
EFFECTS = dict(wait='wait', check='check', uncheck='uncheck', choose='select', press='press',
               find='find', window=None, settings='settings', scroll=None, back='back', stop='stop')


def parse(text):
    parts = json.loads(text)
    if type(parts) is not list or not 1 <= len(parts) <= 8 or any(
            type(name) is not str or name not in TOOLS for name in parts):
        raise ValueError('Invalid tool proposal')
    # No generated free text. Read operands from the actual utterance when a
    # specific step is grounded against the newly observed interface.
    return tuple(Order(TOOLS[name]) for name in parts)


def plan(engine, words, history=(), current=None, progress=None, *, context=''):
    if context == 'controls':
        # A form with no tab strip has different affordances. Describe
        # desired states explicitly, including the direction of a toggle.
        prompt = CONTROL_SPEC+'Speech: '+words
        grammar = GRAMMAR.split('op ::=')[0]+'op ::= '+choices(EFFECTS)
        parts = json.loads(engine.ask(prompt, 64, grammar=grammar, current=current, prefix='["'))
        if all(EFFECTS[part] is not None for part in parts):
            return tuple(Order(EFFECTS[part]) for part in parts)
        context = ''
    prompt = SPEC
    if context:
        prompt += context+'\n'
    if history:
        prompt += 'Previously completed, only for references: '+', '.join(NAMES[o.op] for o in history[-3:])+'\n'
    prompt += 'Speech: '+json.dumps(words, ensure_ascii=False)
    partial = ''
    announced = 0
    def show(chunk):
        nonlocal partial, announced
        partial += chunk
        if progress and '"' in chunk:
            # The grammar permits only unescaped tool names. Publish the
            # completed prefix as soon as the closing quote is decoded.
            count = partial.count('"') // 2
            if count > announced:
                announced = count
                progress(parse('"'.join(partial.split('"')[:2*count])+'"]'))
    text = engine.ask(prompt, 84, grammar=GRAMMAR, current=current, on_token=show, prefix='["')
    return parse(text)


def context_for(scene):
    # No labels, titles or provider strings in the instruction channel.
    if scene.window.browser:
        return 'Current interface: web browser with tabs and document.'
    if not scene.tabs and any(i.visible and i.enabled and (
            i.ops & {'Toggle', 'SelectionItem'} or i.role in ('Button', 'Hyperlink'))
            for i in scene.items):
        return 'controls'
    roles = sorted({i.role for i in scene.items if i.visible and i.enabled and
                    i.role in ('Button', 'CheckBox', 'RadioButton', 'TabItem', 'ListItem', 'TreeItem')})
    return 'Current interface: native window with '+', '.join(roles) if roles else ''


def corroborate(engine, words, commands, current):
    """A second independent speech-only veto. No screen data or action substitutions."""
    prompt = """Check if the Russian user is actually asking the computer to carry out ALL proposed actions.
Reply no for quoted or hypothetical commands, negated or withdrawn steps, dictation, unsupported additions or missing targets. A command followed by a correction authorizes only the corrected choice. Creating a blank tab is different from finding an existing one. Do not treat a reference to an app, topic or menu as a request to launch a program.
Speech: """+json.dumps(words, ensure_ascii=False)+'\nProposed: '+', '.join(
        NAMES[c.op] for c in commands if c.op not in ('wait', 'stop'))
    return engine.ask(prompt, 4, grammar='root ::= "yes" | "no"', current=current, slot=1) == 'yes'
