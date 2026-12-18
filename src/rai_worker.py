"""Run in the separate Ryzen AI 1.9 Python, never import its DLLs into Qt."""
import json,sys,time,psutil
from pathlib import Path
import onnxruntime_genai as og
from vlm_run import build_prompt_chat_template

og.disable_telemetry_events()
now=time.perf_counter
def ms(t):
    return round(1000*(now()-t),1)

class Backend:
    def __init__(self,path):
        self.path=path
        t=now()
        config=og.Config(path)
        if '--profile' in sys.argv:
            config.overlay(json.dumps({'model':{part:{'session_options':{
                'enable_profiling':str(Path('.local/rai').resolve()/f'{kind}-{part}')}} for part in
                ('vision','embedding','decoder')}}))
        self.model=og.Model(config)
        self.load=ms(t)
        self.processor=self.model.create_multimodal_processor()
        self.tokenizer=og.Tokenizer(self.model)

    def infer(self,png,question,limit):
        t=now()
        images=og.Images.open_bytes(png)
        prompt=build_prompt_chat_template(self.path,self.tokenizer,['input.png'],question)
        inputs=self.processor(prompt,images=images)
        pre=ms(t)
        params=og.GeneratorParams(self.model)
        params.set_search_options(max_length=4096,do_sample=False)
        gen=og.Generator(self.model,params)
        stream=self.processor.create_stream()
        setup=ms(t)
        gen.set_inputs(inputs)
        bind=ms(t)
        tokens=[]
        first=None
        while not gen.is_done() and len(tokens)<limit:
            gen.generate_next_token()
            if first is None:
                first=now()
            tokens.append(stream.decode(gen.get_next_tokens()[0]))
        if not tokens:
            raise RuntimeError('No tokens')
        elapsed=ms(t)
        return dict(answer=''.join(tokens),device=self.model.device_type,load_ms=self.load,
                    preprocess_ms=pre,setup_ms=round(setup-pre,1),inputs_ms=round(bind-setup,1),
                    ttft_ms=round((first-t)*1000,1),total_ms=elapsed,tokens=len(tokens),
                    decode_tps=round((len(tokens)-1)/max(now()-first,.0001),2))

if __name__=='__main__':
    kind=sys.argv[1]
    path={'stock':'.local/amd','explicit':'.local/rai/explicit','gemma':'.local/rai/gemma'}[kind]
    if '--pipe' in sys.argv:
        question=json.loads(sys.stdin.buffer.readline())
        png=sys.stdin.buffer.read(8000001)
        if len(png)>8000000:
            raise ValueError('Image too large')
        print('IMPERIO '+json.dumps(Backend(path).infer(png,question,80)))
    else:
        png=Path('.local/prices.png').read_bytes()
        proc=psutil.Process()
        print('PID',proc.pid,flush=True)
        for load in range(1 if '--profile' in sys.argv else 2):
            model=Backend(path)
            for turn in range(2 if not load and '--profile' not in sys.argv else 1):
                cpu=proc.cpu_times()
                result=model.infer(png,'Which offer is least expensive? Give only name and price.',16)
                end=proc.cpu_times()
                print(json.dumps(dict(backend=kind,load=load,turn=turn,rss=proc.memory_info().rss//1048576,
                    cpu_ms=round((end.user+end.system-cpu.user-cpu.system)*1000),**result)),flush=True)
            del model
