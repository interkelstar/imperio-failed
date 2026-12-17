"""Run the official AMD vision graph on a synthetic card."""
import numpy as np
from PIL import Image
import onnxruntime as ort
import time
img=np.asarray(Image.open('.local/prices.png').convert('RGB'),dtype=np.float32)/127.5-1
h,w=img.shape[:2]
planes=np.tile(img.transpose(2,0,1)[None],(2,1,1,1))
patches=planes.reshape(2,3,h//32,2,16,w//32,2,16).transpose(2,5,3,6,1,0,4,7).reshape(-1,1536)
opts=ort.SessionOptions()
opts.log_severity_level=3
opts.intra_op_num_threads=6
print(ort.get_available_providers())
import os,sys,json,collections
if len(sys.argv)>1:
    path=sys.argv[1]
    handle=os.add_dll_directory(os.path.dirname(path))
    ort.register_execution_provider_library('VitisAIExecutionProvider',path)
    device=next(d for d in ort.get_ep_devices() if d.ep_name=='VitisAIExecutionProvider')
    opts.add_provider_for_devices([device],{})
    opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    opts.add_free_dimension_override_by_name('num_patches',800)
    opts.add_free_dimension_override_by_name('num_images',1)
    opts.enable_profiling=True
    opts.profile_file_prefix='.local/amd-profile'
    s=ort.InferenceSession('.local/amd/vision.onnx',opts)
else:
    s=ort.InferenceSession('.local/amd/vision.onnx',opts,providers=['CPUExecutionProvider'])
print(s.get_providers(),flush=True)
for _ in range(3):
    start=time.perf_counter()
    out=s.run(None,dict(pixel_values=patches,image_grid_thw=np.array([[1,h//16,w//16]],dtype=np.int64)))
    print(round((time.perf_counter()-start)*1000),[(x.shape,bool(np.isfinite(x).all())) for x in out])
if opts.enable_profiling:
    with open(s.end_profiling()) as f:
        print(collections.Counter(e.get('args',{}).get('provider') for e in json.load(f)))
