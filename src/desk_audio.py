"""WASAPI capture scoped to a single desktop gesture."""
from threading import Lock

import sounddevice as sd

from next_audio import FRAME_SAMPLES


device_lock=Lock()

def inputs(refresh=False):
    if refresh:
        if not device_lock.acquire(False):
            raise RuntimeError('Microphone busy')
        try:
            sd._terminate()
            sd._initialize()
        finally:
            device_lock.release()
    api=next(a for a in sd.query_hostapis() if a['name']=='Windows WASAPI')
    return [(i,sd.query_devices(i)['name'],i==api['default_input_device']) for i in api['devices']
            if sd.query_devices(i)['max_input_channels']]

def microphone(name):
    items=[i for i,n,default in inputs() if (n==name if name else default)]
    if len(items)!=1:
        raise RuntimeError('Input unavailable')
    return items[0]

def record(session):
    """Only capture during an active gesture. A drop invalidates the session."""


    def callback(data, frames, timing, status):
        if session.released.is_set():
            raise sd.CallbackAbort
        if status:
            session.frames.fail('device_overflow' if status.input_overflow else 'device')
            raise sd.CallbackAbort
        if frames != FRAME_SAMPLES or len(data) != 2 * frames:
            session.frames.fail('packet')
            raise sd.CallbackAbort
        session.frames.put(bytes(data))
        if session.released.is_set():
            raise sd.CallbackAbort

    try:
        with device_lock:
            if session.released.is_set():
                return
            stream = sd.RawInputStream(device=microphone(session.mic), samplerate=16000, channels=1,
                                       dtype='int16', blocksize=FRAME_SAMPLES, latency='low',
                                       callback=callback, extra_settings=sd.WasapiSettings(auto_convert=True))
            try:
                if session.released.is_set():
                    return
                stream.start()
                while not session.released.wait(.04):
                    if not stream.active and not session.released.is_set():
                        session.frames.fail('device')
                        break
                stream.abort()
            finally:
                stream.close()
    except Exception:
        if not session.released.is_set():
            session.frames.fail('device')
