"""No speech engine, UI or microphone. Check the per-chunk attention table lifetime."""
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from desk_encoder import configured


class Encoder:
    training = False
    language_film = None
    downsampling_factor = (1, 2, 1)

    def __init__(self):
        layer = SimpleNamespace(self_attn=SimpleNamespace(qdim=32))
        self.encoder = SimpleNamespace(encoders=[SimpleNamespace(layers=[layer]*n) for n in (4,11,4)])
        self.tables = []
        self.after = lambda: None

    def _forward_chunk(self, x, encoded_len, state, lang_embedding):
        for ds, stack in zip(self.downsampling_factor, self.encoder.encoders):
            for layer in stack.layers:
                self._stream_layer(layer,x,None,state,ds,None,None)
        self.after()
        return x

    def _stream_layer(self, layer, x, cache, state, ds, valid, geometry):
        if not self.tables or self.tables[-1] is not geometry:
            assert geometry == {}
            self.tables.append(geometry)
        geometry[ds] = state


class Chunk(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(sys.modules,modeling_gigaam=SimpleNamespace(ZapformerEncoder=Encoder)))
        self.e = Encoder()
        self.m = SimpleNamespace(training=False, encoder=self.e)
        self.x = SimpleNamespace(shape=(1,4,768), is_cuda=False)
        self.state = SimpleNamespace(position=0, chunk_size=4, left_context=32, valid=None)

    def frame(self):
        return self.e._forward_chunk(self.x, 4, self.state)

    def restored(self):
        for key in ('_forward_chunk','_stream_layer'):
            self.assertNotIn(key,vars(self.e))

    def test_scoped(self):
        with configured(self.m):
            for p in (0,4,8,0):
                self.state.position=p
                self.assertIs(self.frame(),self.x)
            self.assertEqual(self.e.tables,[{}, {}, {}, {}])
        self.restored()

    def test_nested_exception_clears(self):
        self.e.after = self.frame
        with self.assertRaises(RuntimeError),configured(self.m):
            self.frame()
        self.restored()
        self.assertEqual(self.e.tables,[{}])

    def test_other_state(self):
        with configured(self.m):
            self.e.after = lambda:self.e._stream_layer(None,None,None,object(),1,None)
            with self.assertRaises(RuntimeError):
                self.frame()
            self.e.after=lambda:None
            self.frame()
            self.assertEqual(self.e.tables,[{},{}])
        self.restored()

    def test_no_chunk_without_contract(self):
        with configured(self.m):
            with self.assertRaises(RuntimeError),configured(self.m):
                self.fail()
            for position in (-4,1,1.0):
                self.state.position = position
                with self.assertRaises(RuntimeError):
                    self.frame()
        self.assertFalse(self.e.tables)
        self.restored()


if __name__=='__main__':
    unittest.main()
