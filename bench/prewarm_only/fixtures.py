"""Use the published interleave subjects and actual pure desktop formatters."""
import ast
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'src/desk_match.py': '9a29b417567d5b775f70001f6e404efd474189bbf102ce51278bcdeeffa4f733',
    'src/desk_ground.py': 'ea7efa5d96f468265ef2f32060680c2d62636a69701c085f3488ae3335e2b8dd',
    'bench/engine/interleave.py': '41363e66907f6002c29f4c1d30e546377f1f74f9bc1dfa8435e328a80e1482f2',
    'bench/retire_slots/run.py': '64f4ebcf83e5da51aa2d1f52aab6359b6040819f0a33167403061a8ba44febf0',
    'bench/retire_slots/variant.py': 'dacfd630d96a5329309c6042b5244455ce514cb70df03cc6ad5d05363e527d5e',
    'bench/retire_slots/inert.py': 'efa82d72d977b17d70940a003045e8da108cd10944a58edbd68387097c317a3a',
}
METHOD = '8ed4945d41be054186eb10184c682eb1030a170b9bd5b663eeaa4a2b156e1fe4'


def pin(name):
    p = ROOT/name
    assert p.resolve(strict=True) == p
    data = p.read_bytes().replace(b'\r\n', b'\n')
    assert sha256(data).hexdigest() == PINS[name], name
    return data.decode()


class Abstain(Exception):
    pass


def functions(api):
    env = dict(json=json, choices=api.choices, Refused=Abstain)
    for path, names in [
            ('src/desk_ground.py', {'TAB_KIND','SOURCE_KIND','catalog','base_catalog',
                                    'tab_rows','options','number'}),
            ('src/desk_match.py', {'prefix'})]:
        tree = ast.parse(pin(path))
        keep = {}
        for node in tree.body:
            if isinstance(node, ast.FunctionDef):
                keep[node.name] = node
            elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                keep[node.targets[0].id] = node
        tree.body = [node for name, node in keep.items() if name in names]
        assert len(tree.body) == len(names)
        exec(compile(tree, path, 'exec'), env)
    path = ROOT/'src/desk_session.py'
    assert path.resolve(strict=True) == path
    method, = [node for cls in ast.parse(path.read_text('utf8')).body
               if isinstance(cls, ast.ClassDef) and cls.name == 'Session' for node in cls.body
               if isinstance(node, ast.FunctionDef) and node.name == '_prepare']
    assert sha256(ast.dump(method).encode()).hexdigest() == METHOD
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(path), 'exec'), env)
    return SimpleNamespace(**env)


def scenes(fmt):
    tree = ast.parse(pin('bench/engine/interleave.py'))
    literals = {n.targets[0].id:ast.literal_eval(n.value) for n in tree.body
                if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id in ('NAMES', 'PROMPTS')}
    for key, order, index in [('long', list(range(10)), 0), ('short', [4,8,7,2,3], 2)]:
        description, number = literals['PROMPTS'][index]
        target = order.index(int(number)-1)
        words = 'Перейди на подходящую открытую вкладку, '+description
        tabs = [SimpleNamespace(uid=i+1, name=literals['NAMES'][i], selected=i == order[0]) for i in order]
        scene = SimpleNamespace(surface=key, private=False, incomplete=False, tabs=tabs, documents=())
        memory = SimpleNamespace(tabs=())
        header = fmt.prefix(scene, memory)
        assert (len(header) > 600) == (key == 'long') and target != 0
        yield SimpleNamespace(key=key, scene=scene, memory=memory, header=header,
                              words=words, target=target)


def pieces(header):
    """Cumulative, literal prefixes. First the instruction, then up to two rows."""
    head = header[:600]
    lines = head.splitlines(keepends=True)
    for last in [1, *range(3, len(lines), 2), len(lines)]:
        if last == 1 and len(lines) == 1:
            yield head
            return
        yield ''.join(lines[:last])
