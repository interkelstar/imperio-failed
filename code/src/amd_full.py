import sys,time
sys.path.insert(0,'.local/lab')
import onnxruntime_genai as og

start=time.perf_counter()
model=og.Model('.local/amd')
processor=model.create_multimodal_processor()
stream=processor.create_stream()
print('load',time.perf_counter()-start)
image=og.Images.open('.local/prices.png')
prompt='<|im_start|>user\n<|vision_start|><|image_pad|><|vision_end|>Which offer is least expensive? Give only name and price.<|im_end|>\n<|im_start|>assistant\n'
inputs=processor(prompt,images=image)
params=og.GeneratorParams(model)
params.set_search_options(max_length=512,do_sample=False)
gen=og.Generator(model,params)
start=time.perf_counter()
gen.set_inputs(inputs)
for i in range(16):
    if gen.is_done(): break
    gen.generate_next_token()
    if not i: print('first',time.perf_counter()-start)
    print(stream.decode(gen.get_next_tokens()[0]),end='',flush=True)
print('total',time.perf_counter()-start)
