"""Local CPU grounding smoke test, no execution of predicted coordinates."""
import sys,time,os
sys.path.insert(0,'.local/lab')
os.environ['HF_HUB_OFFLINE']='1'
import torch
from transformers import AutoProcessor,Qwen3_5ForConditionalGeneration
from PIL import Image,ImageDraw,ImageFont
torch.set_num_threads(6)
image=Image.new('RGB',(480,480),'white')
draw=ImageDraw.Draw(image)
for i,label in enumerate(['Inventory','Preferences','Sales report']):
    y=30+150*i
    draw.rounded_rectangle((40,y,440,y+95),14,fill='#174576')
    draw.text((240,y+47),label,anchor='mm',font=ImageFont.truetype('arial.ttf',32),fill='white')
image.save('.local/buttons.png')
start=time.perf_counter()
p=AutoProcessor.from_pretrained('.local/microsoft',local_files_only=True)
m=Qwen3_5ForConditionalGeneration.from_pretrained('.local/microsoft',dtype=torch.bfloat16,local_files_only=True).eval()
print('load',time.perf_counter()-start)
messages=[dict(role='system',content=[dict(type='text',text='Ground the requested UI control. Return a click coordinate normalized to 0..1000 in JSON.')]),
          dict(role='user',content=[dict(type='image',image=image),dict(type='text',text='Tap the sales report button.')])]
inputs=p.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False,return_dict=True,return_tensors='pt')
start=time.perf_counter()
with torch.inference_mode():
    output=m.generate(**inputs,max_new_tokens=72,do_sample=False)
print('inference',time.perf_counter()-start)
import re
text=p.decode(output[0,inputs.input_ids.shape[1]:])
print('points',re.findall(r'\[\s*\d+\s*,\s*\d+\s*\]',text), 'tokens',output.shape[1]-inputs.input_ids.shape[1])
