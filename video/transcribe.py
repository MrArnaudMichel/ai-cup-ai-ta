"""Whisper large-v3 transcript with word timestamps -> tx/<name>.json (same format as the CE7024 pipeline)."""
import json, os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

src, dst = sys.argv[1], sys.argv[2]
device = os.environ.get("DEVICE", "cuda")
m = WhisperModel(os.environ.get("WHISPER_MODEL", "large-v3"), device=device, compute_type="int8_float16" if device == "cuda" else "int8")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
audio = np.frombuffer(raw, np.float32)
segs, info = m.transcribe(audio, language="en", word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
res = [{"s": s.start, "e": s.end, "t": s.text, "w": [(w.start, w.end, w.word) for w in s.words]} for s in segs]
json.dump(res, open(dst, "w"), ensure_ascii=False)
print(len(res), "segments")
