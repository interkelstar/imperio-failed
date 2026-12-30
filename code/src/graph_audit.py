"""Check ONNX external data bounds without materializing the weights."""
from pathlib import Path
import sys
sys.path.insert(0,'.local/rai/inspect')
import onnx
from collections import Counter
for folder in (Path('.local/amd'),Path('.local/rai/gemma')):
    for graph in sorted(folder.rglob('*.onnx')):
        model=onnx.load(graph,load_external_data=False)
        references=Counter()
        for tensor in model.graph.initializer:
            if tensor.data_location!=onnx.TensorProto.EXTERNAL:
                continue
            fields={e.key:e.value for e in tensor.external_data}
            data=(graph.parent/fields['location']).resolve()
            assert data.is_relative_to(folder.resolve())
            offset=int(fields.get('offset',0))
            size=data.stat().st_size
            assert 0<=offset<=size and 0<=int(fields.get('length',size-offset))<=size-offset
            references[data.name]+=1
        print(graph.name,graph.parent.name,dict(references),Counter(n.domain for n in model.graph.node))
