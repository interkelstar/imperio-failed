"""Optional local multilingual ranking of visible UI labels."""
from pathlib import Path
import numpy as np

class Ranker:
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        root=Path(__file__).resolve().parents[1]/'.local'/'labels'
        self.translation=None
        folder=root.parent/'translate-ru_en-1_9'
        if (folder/'model/model.bin').is_file():
            try:
                import ctranslate2
                import sentencepiece
                self.pieces=sentencepiece.SentencePieceProcessor(model_file=str(folder/'sentencepiece.model'))
                self.translation=ctranslate2.Translator(str(folder/'model'),compute_type='int8',intra_threads=3)
            except Exception:
                self.translation=None
        self.tokens=Tokenizer.from_file(str(root/'tokenizer.json'))
        self.tokens.enable_padding(pad_id=self.tokens.token_to_id('<pad>'),pad_token='<pad>')
        self.tokens.enable_truncation(max_length=64)
        options=ort.SessionOptions()
        options.intra_op_num_threads=3
        self.model=ort.InferenceSession(str(root/'onnx/model_quint8_avx2.onnx'),options,
                                       providers=['CPUExecutionProvider'])

    def translate(self,text):
        if self.translation is None:
            return ''
        result=self.translation.translate_batch([self.pieces.encode(text,out_type=str)],beam_size=1,max_decoding_length=16)
        return self.pieces.decode(result[0].hypotheses[0]).strip().casefold()

    def encode(self,texts):
        items=self.tokens.encode_batch(texts)
        inputs={'input_ids':np.array([t.ids for t in items],dtype=np.int64),
                'attention_mask':np.array([t.attention_mask for t in items],dtype=np.int64),
                'token_type_ids':np.array([t.type_ids for t in items],dtype=np.int64)}
        hidden=self.model.run(None,{k.name:inputs[k.name] for k in self.model.get_inputs()})[0]
        pooled=(hidden*inputs['attention_mask'][:,:,None]).sum(axis=1)
        return pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-8)
