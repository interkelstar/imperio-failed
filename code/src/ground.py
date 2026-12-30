"""Offline desktop grounding worker. Standard input contains a PNG, never a path."""
import os,sys,json,time,io
sys.path.insert(0,'.local/lab')
os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
import torch
from PIL import Image
from transformers import AutoProcessor,Qwen3_5ForConditionalGeneration

def point(image,target):
    torch.set_num_threads(6)
    processor=AutoProcessor.from_pretrained('.local/deixis',local_files_only=True)
    model=Qwen3_5ForConditionalGeneration.from_pretrained('.local/deixis',dtype=torch.bfloat16,local_files_only=True).eval()
    query=('Locate this GUI element: '+target+'. Output only JSON {"x":integer,"y":integer} '
           'using coordinates from 0 to 1000 or {"not_found":true} if absent.')
    messages=[dict(role='user',content=[dict(type='image',image=image),dict(type='text',text=query)])]
    inputs=processor.apply_chat_template(messages,tokenize=True,enable_thinking=False,
        add_generation_prompt=True,return_dict=True,return_tensors='pt')
    with torch.inference_mode():
        output=model.generate(**inputs,max_new_tokens=36,do_sample=False)
    text=processor.decode(output[0,inputs.input_ids.shape[1]:],skip_special_tokens=True)
    obj=json.loads(text[text.index('{'):text.rindex('}')+1])
    if not obj.get('not_found') and all(type(obj[k])==int and 0<=obj[k]<=1000 for k in ('x','y')):
        return [obj['x'],obj['y']]

if __name__=='__main__':
    if '--test' in sys.argv:
        t=time.perf_counter()
        print(point(Image.open('.local/buttons.png'),'sales report button'),time.perf_counter()-t)
    else:
        target=sys.stdin.buffer.readline().decode().strip()
        print(json.dumps(point(Image.open(io.BytesIO(sys.stdin.buffer.read())),target)))
