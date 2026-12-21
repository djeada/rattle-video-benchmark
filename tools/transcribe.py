"""Transcribe with faster-whisper large-v3 (word timestamps). Run with the soi-whisper python, HF_HUB_OFFLINE=1.
usage: transcribe.py IN.mp3 OUT.json"""
import json, subprocess, sys, time
import numpy as np
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
# decode with ffmpeg ourselves (the installed PyAV chokes on metadata_errors)
audio = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',src,'-f','f32le','-ac','1','-ar','16000','-'],check=True,capture_output=True).stdout, dtype=np.float32)
t = time.time()
try:
    m = WhisperModel("large-v3", device="cuda", compute_type="float16")
    dev = "cuda"
except Exception as e:
    m = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=6)
    dev = "cpu"
segs, info = m.transcribe(audio, language="en", word_timestamps=True, vad_filter=False, beam_size=5,
                          condition_on_previous_text=False)
res = []
for s in segs:
    res.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                "words": [{"w": w.word, "s": w.start, "e": w.end} for w in (s.words or [])]})
    print(f"{s.start:7.1f} {s.text.strip()[:110]}", flush=True)
json.dump({"device": dev, "duration": info.duration, "segments": res}, open(out, "w"))
print("done", dev, round(time.time() - t, 1), "s", flush=True)
