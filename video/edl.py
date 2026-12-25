"""Edit decision list for the HW8 demo video: one camera take with retakes, cut on the Whisper word times.

Units are (start, end, section) on the camera timeline. Bad takes and repeats are left out (see the comments);
long pauses inside a unit are cut by `pieces`, as in the CE7024 pipeline.
"""

import json
import os
import subprocess
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
CAM = os.path.join(HERE, "raw", "cam.mp4")
TX = os.path.join(HERE, "tx", "cam.json") if os.path.exists(os.path.join(HERE, "tx", "cam.json")) else \
    os.path.join(HERE, "tx", "cam_base.json")
FACE_X = 0.5

UNITS = [
    (4.3, 30.4, 1),       # intro
    (32.8, 48.5, 1),      # chat without a project, plain mode
    # left out 48.5-60.7: three failed takes of "For graded work, I keep tiered hints on..."
    (60.7, 66.0, 1),
    (68.8, 101.2, 2),     # project and RAG
    (104.8, 128.6, 3),    # rules question
    # left out 132.0-134.2: false start "Hints go one tier."
    (134.2, 167.3, 4),    # hint tiers ... "the button is disabled,"
    # left out 167.3-169.4: "a new question goes back," (said again just after)
    (169.4, 188.0, 4),    # "a new question goes back to tier 1" ... debug mode
    (190.9, 219.0, 5),    # output check
    # left out 220.9-231.7: first take of "Here Qwen obeyed..." (said again, more fluently)
    (231.7, 240.5, 5),
    (242.6, 257.4, 6),    # no stage picker
    (260.0, 281.6, 6),    # the log ... "the verification fails,"
    # left out 281.6-286.1: "deleting a chat..." (retaken just after)
    (286.1, 289.0, 6),
    (289.9, 312.6, 7),    # conclusion
    # left out 313.3-314.2: "Thank you for listening me" (the THANK YOU card closes the video)
]
PAD_IN, PAD_OUT = 0.10, 0.22


# large-v3 merges the retakes in these spans into stretched words; base.en keeps each take apart.
BASE_SPANS = [(48.3, 66.5), (131.5, 136.25)]


@lru_cache(None)
def words():
    load = lambda f: [(w[0], w[1], w[2]) for s in json.load(open(os.path.join(HERE, "tx", f))) for w in s["w"]]
    main = load(os.path.basename(TX))
    if TX.endswith("cam_base.json"):
        return main
    base = load("cam_base.json")
    inside = lambda w: any(a <= w[0] < b for a, b in BASE_SPANS)
    return sorted([w for w in main if not inside(w)] + [w for w in base if inside(w)])


@lru_cache(None)
def silences(dmin=0.6):
    """Silence runs from an energy envelope (250-3500 Hz) with a threshold relative to the noise floor."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", CAM, "-ac", "1", "-ar", "16000",
                          "-af", "highpass=f=250,lowpass=f=3500", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    hop = 320
    n = len(x) // hop
    e = 10 * np.log10(np.mean(x[:n * hop].reshape(n, hop) ** 2, axis=1) + 1e-10)
    e = np.convolve(e, np.ones(5) / 5, mode="same")
    floor, peak = np.percentile(e, 8), np.percentile(e, 97)
    quiet = e < floor + 0.20 * (peak - floor)
    runs, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * 0.02 >= dmin:
                runs.append((i * 0.02, j * 0.02))
            i = j
        else:
            i += 1
    return tuple(runs)


def pieces(fps=30):
    """Split units on long inner silences (> 0.6 s, keeping 0.2 s on each side, never inside a word)."""
    out = []
    wl = [(max(ws, we - 0.35), we) for ws, we, _ in words()]
    for a, b, sec in UNITS:
        a, b = max(0.0, a - PAD_IN), b + PAD_OUT
        sil = []
        for s, e in silences():
            for ws, we in wl:
                if ws < e and we > s:
                    if (ws + we) / 2 < (s + e) / 2:
                        s = max(s, we)
                    else:
                        e = min(e, ws)
            if e - s > 0.6:
                sil.append((s, e))
        for s, e in sil:
            if s <= a + 0.3 < e < b:
                a = max(a, e - 0.2)
        cuts = [(s, e) for s, e in sil if s > a + 0.3 and e < b - 0.3]
        segs, cur = [], a
        for s, e in cuts:
            segs.append((cur, s + 0.18)); cur = e - 0.2
        segs.append((cur, b))
        for s, e in segs:
            out.append(dict(s=s, n=max(1, round((e - s) * fps)), sec=sec))
    return out
