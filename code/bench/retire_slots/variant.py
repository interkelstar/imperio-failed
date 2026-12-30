"""Build a test-only Engine subclass from the exact pinned methods, in memory."""
import ast
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'src/desk_engine.py': '133fb915d64a6d6fc5960c16911aa1506c1060089288c3befef23ca847d4d947',
    'src/desk_intent.py': 'fb056e8d9176bbc67037e1d90a043f36f767a20c3b5b8d24a551f7da2c9af3d0',
    'bench/engine/transport.py': 'bf088e5b12706426c0f83579acc3fb7d2cc756119f93a519175385a39028f265',
    'bench/engine/compare.py': 'b6d1db4bad3ba4add16507dae4b25d7d33a000fa691ecf74fa26f991d7d78b1c',
    'bench/engine/memory.py': '76b4804b62a079f948ac20c4b789cab814c3df03ca5ffb611bfdf129ce276440',
    'bench/engine/memory_edge.py': 'b05a369b6738f11e909a2d4b3125742f739c3a4ba38d4b389e64bc9fc02d05d2',
}


def pin(name):
    p = ROOT/name
    assert p.resolve(strict=True) == p
    data = p.read_bytes().replace(b'\r\n', b'\n')
    assert sha256(data).hexdigest() == PINS[name], name
    return data.decode()


def build(engine):
    """Keep A unmodified, including its module globals and signed worker launch."""
    path = 'src/desk_engine.py'
    assert Path(engine.__file__).resolve() == ROOT/path
    source = changed = pin(path)

    def replace(before, after):
        nonlocal changed
        assert changed.count(before) == 1
        changed = changed.replace(before, after)

    replace('        self._used = set(self._checks)', '''        self._used = set(self._checks)
        self._baseline = None
        self._changed = set()
        self._uncertain = False''')
    replace('            self._screen |= slot == 1', '''            self._screen |= slot == 1
            if slot in (0, 2):
                self._changed.add(slot)''')
    replace('        except Exception:\n            replies.put(None)', '''        except Exception:
            if not abandon.is_set() and epoch == self._epoch and not self._closed.is_set():
                self._uncertain = True
            replies.put(None)''')
    replace('        finally:\n            if worker and worker.is_alive():', '''        except InterruptedError:
            raise
        except BaseException:
            self._uncertain = True
            raise
        finally:
            if worker and worker.is_alive():''')
    replace('            from desk_intent import PRIME, ATTRIBUTION\n', '')
    replace("""        restore = [(1, '')] if self._screen else []
        restore.append((0, prefix))""", """        reuse = False
        if self._policy:
            from desk_intent import PRIME, ATTRIBUTION
            if self._baseline is not None and self._baseline is not self.proc:
                self._uncertain = True
            reuse = (not self._uncertain and self.proc is not None and self.proc.poll() is None
                     and self._baseline is self.proc and prefix == self._public == PRIME)
        restore = [(1, '')] if self._screen or self._uncertain else []
        if not reuse or 0 in self._changed:
            restore.append((0, prefix))""")
    replace("""            restore.append((2, ATTRIBUTION if prefix == PRIME else ''))
            reset = self._checks if prefix != self._public else self._used""", """            if not reuse or 2 in self._changed:
                restore.append((2, ATTRIBUTION if prefix == PRIME else ''))
            reset = self._checks if self._uncertain or prefix != self._public else self._used""")
    replace('                    self._used.clear()', '''                    self._used.clear()
                    self._baseline = self.proc
                    self._changed.clear()
                    self._uncertain = False''')
    patch = ''.join(unified_diff(source.splitlines(True), changed.splitlines(True),
                                 'a/'+path, 'b/'+path))
    # Compile only the pinned class's changed methods. No replacement of Engine,
    # its sys.modules entry or its globals. Profile still owns network checks.
    tree = ast.parse(changed)
    cls, = [c for c in tree.body if isinstance(c, ast.ClassDef) and c.name == 'Engine']
    names = {'_launch', '_receive', '_infer', '_restore', 'prime'}
    methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {m.name for m in methods} == names
    scope = {}
    exec(compile(ast.Module(body=methods, type_ignores=[]), '<retire_slots>', 'exec'),
         vars(engine), scope)
    return type('Selective', (engine.Engine,), scope), patch
