"""HW8 demo montage in the CE7024 Group 6 style (brief_montage_DA): frame-by-frame compositing piped to ffmpeg.

The slide frame of the brief's main layout shows the screen recording of the app, or an insert card. The screen
recording is retimed so that each on-screen action lands on the word that names it (timeline.py).

Usage: montage.py --scale 0.333 --out preview.mp4 [--t0 0 --t1 30]
"""

import argparse
import bisect
import difflib
import json
import os
import random
import re
import subprocess
import sys
import time
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import edl
import timeline

ap = argparse.ArgumentParser()
ap.add_argument("--scale", type=float, default=1.0)
ap.add_argument("--out", required=True)
ap.add_argument("--t0", type=float, default=0.0)
ap.add_argument("--t1", type=float, default=1e9)
ap.add_argument("--cq", type=int, default=20)
args = ap.parse_args()

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
SC = args.scale
W, H = int(round(1920 * SC / 2) * 2), int(round(1080 * SC / 2) * 2)


def p(v):
    return int(round(v * SC))


# ---------------------------------------------------------------- palette and fonts (brief, section 2)
INK = (31, 28, 59); VIO = (91, 68, 203); ORA = (240, 160, 48); CREAM = (247, 245, 239)
SQ1 = (239, 236, 227); SQ2 = (233, 229, 218); WHITE = (255, 255, 255); GREY = (107, 104, 128)
FI = os.path.join(HERE, "fonts") + "/"
FM = "/usr/share/fonts/jetbrains-mono-fonts/"
CJK = "/usr/share/fonts/google-noto-sans-cjk-vf-fonts/NotoSansCJK-VF.ttc"
_fc = {}


def font(kind, size):
    key = (kind, size)
    if key in _fc:
        return _fc[key]
    s = max(6, p(size))
    if kind in ("cjk", "cjkm"):
        f = ImageFont.truetype(CJK, s, index=3); f.set_variation_by_name("Bold" if kind == "cjk" else "Medium")
    elif kind.startswith("mono"):
        f = ImageFont.truetype(FM + {"mono": "JetBrainsMono-Bold.otf", "monoX": "JetBrainsMono-ExtraBold.otf",
                                     "monoM": "JetBrainsMono-Medium.otf"}[kind], s)
    else:
        f = ImageFont.truetype(FI + {"reg": "Inter-Regular.ttf", "med": "Inter-Medium.ttf", "semi": "Inter-SemiBold.ttf",
                                     "bold": "Inter-Bold.ttf"}[kind], s)
    _fc[key] = f
    return f


def is_cjk(ch):
    return "⺀" <= ch <= "鿿" or "豈" <= ch <= "﫿"


def runs(text):
    out = []
    for ch in text:
        c = is_cjk(ch)
        if out and out[-1][0] == c:
            out[-1][1] += ch
        else:
            out.append([c, ch])
    return out


def text_w(text, kind, size, cjkkind="cjkm"):
    return sum(font(cjkkind if c else kind, size).getlength(t) for c, t in runs(text))


def draw_text(d, x, y, text, kind, size, fill, cjkkind="cjkm"):
    asc = font(kind, size).getmetrics()[0]
    cx = x
    for c, t in runs(text):
        f = font(cjkkind if c else kind, size)
        d.text((cx, y + asc), t, font=f, fill=fill, anchor="ls")
        cx += f.getlength(t)
    return cx


def rrect(d, box, r, fill=None, outline=None, width=0):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def card(img, x, y, w, h, r=16, bw=5, shadow=9, fill=WHITE):
    d = ImageDraw.Draw(img)
    rrect(d, (p(x + shadow), p(y + shadow), p(x + w + shadow), p(y + h + shadow)), p(r), fill=INK)
    rrect(d, (p(x), p(y), p(x + w), p(y + h)), p(r), fill=fill, outline=INK, width=max(1, p(bw)))
    return d


def make_bg():
    random.seed(11)
    img = Image.new("RGB", (W, H), CREAM); d = ImageDraw.Draw(img)
    for gx in range(0, 1920, 64):
        for gy in range(0, 1080, 64):
            r = random.random()
            if r < 0.16:
                d.rectangle((p(gx), p(gy), p(gx + 64) - 1, p(gy + 64) - 1), fill=SQ1)
            elif r < 0.24:
                d.rectangle((p(gx), p(gy), p(gx + 64) - 1, p(gy + 64) - 1), fill=SQ2)
    return img


BG = make_bg()

# ---------------------------------------------------------------- layout (brief, section 3)
SL = (60, 58, 1408, 792)
CAM = (1514, 58, 352, 462)
NAME = (1514, 548, 352, 70)
SECT = (1514, 644, 352, 150)
SQY, SQS, SQG = 822, 44, 7.3
SUBY = 948
NAME_ZH = "莫亞杰"
TOPIC = "Guided AI TA · CE6102 HW8"
SECTION = {1: "A general AI TA", 2: "Projects & RAG", 3: "A rules question", 4: "Hint tiers",
           5: "Output check", 6: "Generic design & log", 7: "Summary"}
NSEC = 7

_layout_cache = {}


def layout_base(sec, vis_i, n_vis):
    key = (sec, vis_i)
    if key in _layout_cache:
        return _layout_cache[key]
    img = BG.copy()
    card(img, SL[0] - 6, SL[1] - 6, SL[2] + 12, SL[3] + 12, r=20, bw=6, shadow=11)
    card(img, CAM[0] - 5, CAM[1] - 5, CAM[2] + 10, CAM[3] + 10, r=18, bw=5, shadow=9, fill=INK)
    d = card(img, *NAME, r=14, bw=4, shadow=7)
    draw_text(d, p(NAME[0] + 22), p(NAME[1] + 12), NAME_ZH, "semi", 33, INK, cjkkind="cjk")
    d = card(img, *SECT, r=14, bw=4, shadow=7)
    draw_text(d, p(SECT[0] + 22), p(SECT[1] + 20), f"SECTION {sec:02d}/{NSEC:02d}", "mono", 17, ORA)
    pg = f"{vis_i:02d}/{n_vis}"
    draw_text(d, p(SECT[0] + SECT[2] - 20) - text_w(pg, "monoM", 15), p(SECT[1] + 21), pg, "monoM", 15, GREY)
    words, lines, cur = SECTION[sec].split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if text_w(t, "bold", 29) > p(SECT[2] - 44) and cur:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    for i, ln in enumerate(lines[:2]):
        draw_text(d, p(SECT[0] + 22), p(SECT[1] + 52 + i * 38), ln, "bold", 29, INK)
    for i in range(NSEC):
        x = SECT[0] + i * (SQS + SQG)
        d.rounded_rectangle((p(x + 4), p(SQY + 4), p(x + SQS + 4), p(SQY + SQS + 4)), radius=p(9), fill=INK)
        d.rounded_rectangle((p(x), p(SQY), p(x + SQS), p(SQY + SQS)), radius=p(9), fill=ORA if i + 1 == sec else WHITE,
                            outline=INK, width=max(1, p(3)))
        s = str(i + 1)
        draw_text(d, p(x + SQS / 2) - text_w(s, "mono", 19) / 2, p(SQY + 9), s, "mono", 19, INK)
    arr = np.asarray(img).copy()
    _layout_cache[key] = arr
    return arr


def round_mask(w, h, r):
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return (np.asarray(m).astype(np.float32) / 255.0)[..., None]


CAM_MASK = round_mask(p(CAM[2]), p(CAM[3]), p(14))
SL_MASK = round_mask(p(SL[2]), p(SL[3]), p(14))


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- timeline: camera pieces
PIECES = edl.pieces(FPS)
INTRO_N, OUTRO_N, WIPE_N = int(3.0 * FPS), int(3.6 * FPS), int(0.5 * FPS)
t = INTRO_N
for pc in PIECES:
    pc["o"] = t; t += pc["n"]
SPEECH_END = t
TOTAL = SPEECH_END + OUTRO_N


def src_to_out(ts):
    """Camera time -> output frame (a time inside a cut snaps to the next kept piece)."""
    for pc in PIECES:
        if ts < pc["s"]:
            return pc["o"]
        if ts < pc["s"] + pc["n"] / FPS:
            return pc["o"] + int((ts - pc["s"]) * FPS)
    return SPEECH_END


def piece_at(fr):
    for pc in PIECES:
        if pc["o"] <= fr < pc["o"] + pc["n"]:
            return pc
    return PIECES[-1] if fr >= SPEECH_END else PIECES[0]


# ---------------------------------------------------------------- subtitles: spoken text aligned on the kept words
def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def build_subs():
    kept = []
    for ws, we, wt in edl.words():
        m = (ws + we) / 2
        pc = next((q for q in PIECES if q["s"] <= m < q["s"] + q["n"] / FPS), None)
        if pc:
            kept.append((pc["o"] / FPS + ws - pc["s"], pc["o"] / FPS + min(we - pc["s"], pc["n"] / FPS), norm(wt)))
    script = open(os.path.join(HERE, "spoken.txt")).read().split()
    sm = difflib.SequenceMatcher(None, [norm(w) for w in script], [k[2] for k in kept], autojunk=False)
    times = [None] * len(script)
    for a, b, n in sm.get_matching_blocks():
        for i in range(n):
            times[a + i] = (kept[b + i][0], kept[b + i][1])
    known = [i for i, t_ in enumerate(times) if t_]
    for i in range(len(script)):  # interpolate unmatched words between their matched neighbours
        if times[i] is None:
            lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
            if lo is None:
                times[i] = times[hi]
            elif hi is None:
                times[i] = times[lo]
            else:
                f = (i - lo) / (hi - lo)
                tt = times[lo][1] + (times[hi][0] - times[lo][1]) * f
                times[i] = (tt, tt + 0.2)
    cues, cur = [], []
    for i, w in enumerate(script):
        gap = cur and times[i][0] - times[cur[-1]][1] > 0.7
        if cur and (len(" ".join(script[j] for j in cur + [i])) > 62 or gap):
            cues.append(cur); cur = []
        cur.append(i)
        if re.search(r"[.?!:]$", w) and len(" ".join(script[j] for j in cur)) > 25:
            cues.append(cur); cur = []
    if cur:
        cues.append(cur)
    out = []
    for c in cues:
        out.append([int(times[c[0]][0] * FPS), int((times[c[-1]][1] + 0.25) * FPS), " ".join(script[j] for j in c)])
    for i in range(len(out) - 1):
        if out[i + 1][0] - out[i][1] < 8:
            out[i][1] = out[i + 1][0]
        out[i][1] = min(out[i][1], out[i + 1][0])
    return out


SUBS = build_subs()


def sub_at(fr):
    for a, b, tx in SUBS:
        if a <= fr < b:
            return tx
    return None


# ---------------------------------------------------------------- visuals (screen recording and cards)
SCREEN = os.path.join(HERE, "screen", "demo")
META = json.load(open(os.path.join(SCREEN, "meta.json")))
FR_TS = [f[0] for f in META["frames"]]
FR_NAME = [f[1] for f in META["frames"]]
MARK = {}
for ts_, name in META["marks"]:
    MARK.setdefault(name, ts_)


def mark_t(name):
    if name not in MARK:
        raise KeyError(f"screen marker {name!r} not found; markers: {sorted(MARK)}")
    return MARK[name]


VIS = []  # dicts: o (start frame), e (end frame), kind, ...
for i, v in enumerate(timeline.VISUALS):
    VIS.append(dict(v, o=src_to_out(v["at"]) if i else INTRO_N))
for i, v in enumerate(VIS):
    v["e"] = VIS[i + 1]["o"] if i + 1 < len(VIS) else SPEECH_END
    v["i"] = i + 1
    if v["kind"] == "screen":
        # (output frame, screen time) control points: the clip starts at `from`, each anchor lands on its word
        pts = [(v["o"], mark_t(v["from"]))]
        for at, mk in v.get("anchors", []):
            pts.append((src_to_out(at), mark_t(mk)))
        pts.append((v["e"], mark_t(v["to"])))
        v["pts"] = pts
    elif v["kind"] == "card":
        v["steps"] = [src_to_out(a) for a in v.get("reveal", [])]


def screen_time(v, fr):
    """Within each pair of control points: hold, then play at 1x so the action arrives on the word; if the action
    is longer than the speech, play it faster instead."""
    pts = v["pts"]
    for (f0, t0), (f1, t1) in zip(pts, pts[1:]):
        if fr < f1 or (f1, t1) == pts[-1]:
            span_out = max(1, f1 - f0) / FPS
            span_scr = max(0.0, t1 - t0)
            if span_scr <= span_out:
                start = f1 / FPS - span_scr
                return t0 + max(0.0, fr / FPS - start)
            return t0 + (fr - f0) / FPS * span_scr / span_out
    return pts[-1][1]


_jpg = {"name": None, "img": None}


def screen_frame(ts_):
    i = max(0, bisect.bisect_right(FR_TS, ts_) - 1)
    if _jpg["name"] != FR_NAME[i]:
        im = cv2.cvtColor(cv2.imread(os.path.join(SCREEN, "frames", FR_NAME[i])), cv2.COLOR_BGR2RGB)
        _jpg["name"], _jpg["img"] = FR_NAME[i], im
    return _jpg["img"]


_cards = {}


def card_img(name, k):
    key = (name, k)
    if key not in _cards:
        im = cv2.cvtColor(cv2.imread(os.path.join(HERE, "cards", f"{name}_{k}.png")), cv2.COLOR_BGR2RGB)
        _cards[key] = im
    return _cards[key]


def zoom_at(v, fr):
    """(rect in 1920x1080 source px, f) of the zoom active at this frame."""
    for at, dur, rect in v.get("zooms", []):
        st = src_to_out(at); en = min(st + int(dur * FPS), v["e"] - int(0.3 * FPS))
        if st <= fr < en:
            r = int(0.45 * FPS)
            return rect, min(ease((fr - st) / r), ease((en - fr) / r))
    return None


def fit(src, rect, f, tw, th):
    """Crop toward `rect` (16:9 grown, with margin) by fraction f, resize to the slide frame, orange box on rect."""
    sh, sw = src.shape[:2]
    if rect is None or f <= 0.001:
        return cv2.resize(src, (tw, th), interpolation=cv2.INTER_AREA)
    x, y, w, h = rect
    mx, my = w * 0.12 + 30, h * 0.12 + 30
    cx0, cy0, cw, ch = x - mx, y - my, w + 2 * mx, h + 2 * my
    if cw / ch > sw / sh:
        ch = cw * sh / sw
    else:
        cw = ch * sw / sh
    cw, ch = min(cw, sw), min(ch, sh)
    cx = min(max(x + w / 2 - cw / 2, 0), sw - cw); cy = min(max(y + h / 2 - ch / 2, 0), sh - ch)
    vx, vy, vw, vh = cx * f, cy * f, sw + (cw - sw) * f, sh + (ch - sh) * f
    crop = src[int(vy):int(vy + vh), int(vx):int(vx + vw)]
    out = cv2.resize(crop, (tw, th), interpolation=cv2.INTER_AREA if vw > tw else cv2.INTER_CUBIC)
    s = tw / vw
    bx, by, bw, bh = (x - vx) * s, (y - vy) * s, w * s, h * s
    ov = out.copy()
    cv2.rectangle(ov, (int(bx), int(by)), (int(bx + bw), int(by + bh)), ORA, max(2, p(5)), lineType=cv2.LINE_AA)
    return cv2.addWeighted(ov, min(1.0, f * 1.3), out, 1 - min(1.0, f * 1.3), 0)


def vis_at(fr):
    for v in VIS:
        if v["o"] <= fr < v["e"]:
            return v
    return VIS[-1] if fr >= SPEECH_END else VIS[0]


def render_vis(v, fr):
    tw, th = p(SL[2]), p(SL[3])
    if v["kind"] == "screen":
        z = zoom_at(v, fr)
        return fit(screen_frame(screen_time(v, fr)), *(z if z else (None, 0)), tw, th)
    k = sum(1 for s in v["steps"] if fr >= s)
    cur = cv2.resize(card_img(v["name"], k), (tw, th), interpolation=cv2.INTER_AREA)
    if k > 0:
        a = ease((fr - v["steps"][k - 1]) / (0.35 * FPS))
        if a < 1:
            prev = cv2.resize(card_img(v["name"], k - 1), (tw, th), interpolation=cv2.INTER_AREA)
            cur = (prev * (1 - a) + cur * a).astype(np.uint8)
    return cur


# ---------------------------------------------------------------- camera
class Reader:
    def __init__(self, pc):
        self.n = pc["n"]; self.i = 0; self.last = None
        cmd = ["ffmpeg", "-v", "error", "-ss", f"{pc['s']:.3f}", "-i", edl.CAM, "-t", f"{pc['n'] / FPS + 0.2:.3f}",
               "-vf", f"fps={FPS},hqdn3d=1.5:1.5:4:4,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
               "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def read(self):
        if self.proc.stdout.closed:
            return self.last
        buf = self.proc.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            self.last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        self.i += 1
        if self.i >= self.n:
            self.close()
        return self.last

    def close(self):
        try:
            self.proc.stdout.close(); self.proc.kill()
        except Exception:
            pass


_reader = {"idx": -1, "r": None, "frame": None, "fr": None}


def cam_frame(fr):
    if _reader["fr"] == fr:
        return _reader["frame"]
    _reader["fr"] = fr
    for idx, pc in enumerate(PIECES):
        if pc["o"] <= fr < pc["o"] + pc["n"]:
            break
    else:
        return _reader["frame"]
    if _reader["idx"] != idx:
        if _reader["r"]:
            _reader["r"].close()
        _reader["r"] = Reader(pc); _reader["idx"] = idx
        for _ in range(fr - pc["o"]):
            _reader["r"].read()
    f = _reader["r"].read()
    if f is not None:
        _reader["frame"] = f
    return _reader["frame"]


FACE = cv2.FaceDetectorYN.create(os.path.join(HERE, "models", "yunet.onnx"), "", (320, 180), 0.7)
_track = {"x": edl.FACE_X, "y": 0.4, "n": 0}


def face_pos(full):
    st = _track; st["n"] += 1
    if st["n"] % 5 == 1:
        sm = cv2.resize(full, (320, int(320 * full.shape[0] / full.shape[1])))
        FACE.setInputSize((sm.shape[1], sm.shape[0]))
        _, fs = FACE.detect(cv2.cvtColor(sm, cv2.COLOR_RGB2BGR))
        if fs is not None and len(fs):
            x, y, w, h = max(fs, key=lambda f: f[2] * f[3])[:4]
            fx, fy = (x + w / 2) / sm.shape[1], (y + h / 2) / sm.shape[0]
            k = 0.2 if st["n"] > 1 else 1.0
            st["x"] += k * (fx - st["x"]); st["y"] += k * (fy - st["y"])
    return st["x"], st["y"]


def cam_small(full):
    bw, bh = p(CAM[2]), p(CAM[3])
    fx, fy = face_pos(full)
    ch = int(H * 0.86); cw = int(ch * bw / bh)
    cx = min(max(int(fx * W - cw / 2), 0), W - cw)
    cy = min(max(int(fy * H - 0.42 * ch), 0), H - ch)
    return cv2.resize(full[cy:cy + ch, cx:cx + cw], (bw, bh), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- overlays
_ov = {}


def rgba_blit(dst, ov, x, y, alpha=1.0):
    h, w = ov.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    o = ov[y0 - y:y1 - y, x0 - x:x1 - x]
    a = o[..., 3:4].astype(np.float32) / 255 * alpha
    dst[y0:y1, x0:x1] = (dst[y0:y1, x0:x1] * (1 - a) + o[..., :3] * a).astype(np.uint8)


def sub_overlay(text, pill):
    key = (text, pill)
    if key in _ov:
        return _ov[key]
    size = 34 if pill else 36
    tw = text_w(text, "semi", size)
    padx, pady = p(26), p(12)
    hh = p(size * 1.45) + 2 * pady
    img = Image.new("RGBA", (int(tw) + 2 * padx + p(10), hh + p(10)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    if pill:
        rrect(d, (p(5), p(5), int(tw) + 2 * padx + p(5), hh + p(5) - 1), p(14), fill=INK + (255,))
        rrect(d, (0, 0, int(tw) + 2 * padx, hh - 1), p(14), fill=WHITE + (255,), outline=INK + (255,), width=max(1, p(3)))
    draw_text(d, padx, pady + p(2), text, "semi", size, INK + (255,))
    arr = np.asarray(img).copy(); _ov[key] = arr
    return arr


def nametag_overlay():
    if "tag" in _ov:
        return _ov["tag"]
    img = Image.new("RGBA", (p(720), p(170)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    nw = text_w(NAME_ZH, "semi", 46, "cjk")
    rrect(d, (p(6), p(6), p(6) + nw + p(44), p(6) + p(76)), p(12), fill=INK + (255,))
    rrect(d, (0, 0, nw + p(44), p(76)), p(12), fill=WHITE + (255,), outline=INK + (255,), width=max(1, p(4)))
    draw_text(d, p(22), p(10), NAME_ZH, "semi", 46, INK + (255,), "cjk")
    tw = text_w(TOPIC, "med", 17)
    rrect(d, (0, p(92), tw + p(24), p(126)), p(8), fill=ORA + (255,), outline=INK + (255,), width=max(1, p(2)))
    draw_text(d, p(12), p(98), TOPIC, "med", 17, INK + (255,))
    arr = np.asarray(img).copy(); _ov["tag"] = arr
    return arr


def chip(name, dotc, size=30):
    key = ("chip", name, size)
    if key in _ov:
        return _ov[key]
    tw = text_w(name, "semi", size, "cjk")
    w, h = int(tw + p(70)), p(size * 1.9)
    img = Image.new("RGBA", (w + p(6), h + p(6)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    rrect(d, (p(4), p(4), w + p(4), h + p(4) - 1), h // 2, fill=INK + (255,))
    rrect(d, (0, 0, w, h - 1), h // 2, fill=WHITE + (255,), outline=INK + (255,), width=max(1, p(3)))
    d.ellipse((p(20), h // 2 - p(7), p(34), h // 2 + p(7)), fill=dotc + (255,))
    draw_text(d, p(46), (h - p(size * 1.25)) // 2, name, "semi", size, INK + (255,), "cjk")
    arr = np.asarray(img).copy(); _ov[key] = arr
    return arr


def title_card_overlay(big, small, sub=None):
    key = ("title", big, small, sub)
    if key in _ov:
        return _ov[key]
    img = Image.new("RGBA", (W, p(330)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    sw_ = text_w(small, "monoM", 18)
    draw_text(d, W // 2 - sw_ / 2, 0, small, "monoM", 18, GREY + (255,))
    bw_ = text_w(big, "monoX", 92)
    bx, by, bwid, bh = W // 2 - bw_ / 2 - p(46), p(44), bw_ + p(92), p(140)
    rrect(d, (bx + p(10), by + p(10), bx + bwid + p(10), by + bh + p(10)), p(18), fill=INK + (255,))
    rrect(d, (bx, by, bx + bwid, by + bh), p(18), fill=WHITE + (255,), outline=INK + (255,), width=max(1, p(6)))
    draw_text(d, W // 2 - bw_ / 2, by + p(14), big, "monoX", 92, INK + (255,))
    if sub:
        sw2 = text_w(sub, "mono", 20)
        draw_text(d, W // 2 - sw2 / 2, by + bh + p(30), sub, "mono", 20, ORA + (255,))
    arr = np.asarray(img).copy(); _ov[key] = arr
    return arr


# ---------------------------------------------------------------- scenes
FULLCAM = (INTRO_N, INTRO_N)  # no full-screen camera after the intro: straight to the layout


def scene_layout(fr, cam):
    pc = piece_at(fr)
    v = vis_at(fr)
    out = layout_base(pc["sec"], v["i"], len(VIS)).copy()
    cur = render_vis(v, fr)
    x0, y0 = p(SL[0]), p(SL[1])
    if fr - v["o"] < WIPE_N and v["i"] > 1 and v["o"] > FULLCAM[1]:  # small wipe when the visual changes
        prev = render_vis(VIS[v["i"] - 2], v["o"] - 1)
        k = ease((fr - v["o"]) / WIPE_N); tw = cur.shape[1]
        bar = int(-p(200) + k * (tw + p(260)))
        img = prev.copy()
        if bar > 0:
            img[:, :min(bar, tw)] = cur[:, :min(bar, tw)]
        for bx, bwid, col in [(bar, p(110), VIO), (bar + p(110), p(28), ORA)]:
            a, b = max(0, bx), min(tw, bx + bwid)
            if b > a:
                img[:, a:b] = col
        cur = img
    reg = out[y0:y0 + cur.shape[0], x0:x0 + cur.shape[1]]
    out[y0:y0 + cur.shape[0], x0:x0 + cur.shape[1]] = (reg * (1 - SL_MASK) + cur * SL_MASK).astype(np.uint8)
    if cam is not None:
        cs = cam_small(cam); cx, cy = p(CAM[0]), p(CAM[1])
        reg = out[cy:cy + cs.shape[0], cx:cx + cs.shape[1]]
        out[cy:cy + cs.shape[0], cx:cx + cs.shape[1]] = (reg * (1 - CAM_MASK) + cs * CAM_MASK).astype(np.uint8)
    tx = sub_at(fr)
    if tx:
        ov = sub_overlay(tx, False)
        rgba_blit(out, ov, p(SL[0] + SL[2] / 2) - ov.shape[1] // 2 + p(5), p(SUBY) - ov.shape[0] // 2)
    return out


def scene_fullcam(fr, cam):
    out = cam.copy() if cam is not None else np.zeros((H, W, 3), np.uint8)
    k = ease((fr - FULLCAM[0] - 6) / 10)
    rgba_blit(out, nametag_overlay(), p(40) - int((1 - k) * p(60)), p(36), alpha=k)
    tx = sub_at(fr)
    if tx:
        ov = sub_overlay(tx, True); rgba_blit(out, ov, W // 2 - ov.shape[1] // 2, p(1000) - ov.shape[0])
    return out


INTRO_BIG, INTRO_SMALL = "GUIDED AI TA", "CE6102 · HOMEWORK 8 · TESTED ON AI CUP 2026"


def scene_intro(fr):
    out = np.asarray(BG).copy()
    tc = title_card_overlay(INTRO_BIG, INTRO_SMALL)
    k = ease((fr - 4) / 12)
    if k > 0:
        s = 0.9 + 0.1 * k
        ov = cv2.resize(tc, (int(tc.shape[1] * s), int(tc.shape[0] * s))) if s < 0.999 else tc
        rgba_blit(out, ov, W // 2 - ov.shape[1] // 2, p(330) - int(p(44) * s), alpha=k)
    c = chip(NAME_ZH, VIO)
    kk = ease((fr - 22) / 9)
    if kk > 0:
        rgba_blit(out, c, W // 2 - c.shape[1] // 2, p(560) + int((1 - kk) * p(26)), alpha=kk)
    return out


def scene_outro(fr):
    out = np.asarray(BG).copy()
    tc = title_card_overlay("THANK YOU", "CE6102 · HOMEWORK 8 · GUIDED AI TA", "QUESTIONS WELCOME")
    k = ease((fr - 6) / 12)
    if k > 0:
        rgba_blit(out, tc, 0, p(330) - p(44), alpha=k)
    c = chip(NAME_ZH, VIO, 26)
    kk = ease((fr - 22) / 9)
    if kk > 0:
        rgba_blit(out, c, W // 2 - c.shape[1] // 2, p(610) + int((1 - kk) * p(22)), alpha=kk)
    fade = ease((fr - (OUTRO_N - 24)) / 22)
    if fade > 0:
        out = (out * (1 - fade) + np.asarray(BG) * fade).astype(np.uint8)
    return out


def wipe(a, b, k):
    out = a.copy(); bar = int(-p(260) + k * (W + p(300)))
    if bar > 0:
        out[:, :min(bar, W)] = b[:, :min(bar, W)]
    for bx, bwid, col in [(bar, p(150), VIO), (bar + p(150), p(36), ORA)]:
        x0, x1 = max(0, bx), min(W, bx + bwid)
        if x1 > x0:
            out[:, x0:x1] = col
    return out


LAST = {"layout": None}


def frame(fr):
    if fr < INTRO_N:
        a = scene_intro(fr)
        if fr >= INTRO_N - WIPE_N:
            return wipe(a, scene_layout(INTRO_N, cam_frame(INTRO_N)), ease((fr - (INTRO_N - WIPE_N)) / WIPE_N))
        return a
    if fr >= SPEECH_END:
        o = fr - SPEECH_END
        if o < WIPE_N and LAST["layout"] is not None:
            return wipe(LAST["layout"], scene_outro(o), ease(o / WIPE_N))
        return scene_outro(o)
    cam = cam_frame(fr)
    st, en = FULLCAM
    if st <= fr < en:
        return scene_fullcam(fr, cam)
    if en > st and en <= fr < en + WIPE_N:
        return wipe(scene_fullcam(fr, cam), scene_layout(fr, cam), ease((fr - en) / WIPE_N))
    LAST["layout"] = scene_layout(fr, cam)
    return LAST["layout"]


# ---------------------------------------------------------------- audio: denoise, high-pass, compression, -16 LUFS
def clean_voice(out, sr):
    """Room echo off (late-reverb suppression, dereverb.py), then denoise, high-pass, and a soft expander."""
    from dereverb import dereverb
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", edl.CAM, "-ac", "1", "-ar", str(sr), "-af", "highpass=f=80",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    # t60 0.9 s, alpha 2: the tail 50-250 ms after speech drops from -23.6 to -29.3 dB re. speech (measured)
    z = dereverb(np.frombuffer(raw, np.float32).copy(), sr, t60=0.9, alpha=2.0, floor_db=-18)
    tmp = out + ".dry.f32"; z.tofile(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", tmp, "-af",
                    "highpass=f=100,afftdn=nf=-30:nr=12:tn=1,lowpass=f=12000,"
                    "agate=threshold=0.015:ratio=2:range=0.25:attack=5:release=160",
                    "-f", "f32le", out], check=True)
    os.remove(tmp)


def build_audio(path_wav, f0, f1):
    sr = 48000
    clean = os.path.join(HERE, "work", "voice_clean.f32")
    os.makedirs(os.path.dirname(clean), exist_ok=True)
    if not os.path.exists(clean):  # process the whole take once, so the noise profile is stable across cuts
        clean_voice(clean, sr)
    x_all = np.fromfile(clean, np.float32)
    chunks = [np.zeros(int(INTRO_N / FPS * sr), np.float32)]
    fd = int(0.012 * sr)
    for pc in PIECES:
        a = int(pc["s"] * sr); n = int(round(pc["n"] / FPS * sr))
        x = x_all[a:a + n].copy(); x = np.pad(x, (0, max(0, n - len(x))))[:n]
        x[:fd] *= np.linspace(0, 1, fd); x[-fd:] *= np.linspace(1, 0, fd)
        chunks.append(x)
    chunks.append(np.zeros(int(OUTRO_N / FPS * sr), np.float32))
    y = np.concatenate(chunks)[int(f0 / FPS * sr):int(f1 / FPS * sr)]
    tmp = path_wav + ".raw.wav"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af",
                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-16:TP=-1.5:LRA=9,alimiter=limit=0.79:level=false",
                    "-ar", str(sr), path_wav], check=True)
    os.remove(tmp)


if __name__ == "__main__":
    print(f"total {TOTAL / FPS:.1f}s, {len(PIECES)} pieces, {len(SUBS)} subs, {len(VIS)} visuals", file=sys.stderr)
    f0 = max(0, int(args.t0 * FPS)); f1 = min(TOTAL, int(args.t1 * FPS))
    wav = args.out + ".wav"
    build_audio(wav, f0, f1)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr",
                            "-cq", str(args.cq), "-b:v", "0", "-maxrate", "14M", "-bufsize", "20M", "-profile:v", "high",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest",
                            "-movflags", "+faststart", args.out], stdin=subprocess.PIPE)
    t_start = time.time()
    for fr in range(f0, f1):
        enc.stdin.write(np.ascontiguousarray(frame(fr), dtype=np.uint8).tobytes())
        if (fr - f0) % 900 == 0:
            print(f"frame {fr}/{f1}  {time.time() - t_start:.0f}s", file=sys.stderr, flush=True)
    enc.stdin.close(); enc.wait(); os.remove(wav)
    json.dump({"total_s": TOTAL / FPS, "subs": [(a / FPS, b / FPS, t_) for a, b, t_ in SUBS],
               "visuals": [(v["o"] / FPS, v["e"] / FPS, v["kind"], v.get("name", v.get("from"))) for v in VIS]},
              open(args.out + ".json", "w"), indent=1, ensure_ascii=False)
    print("done", args.out, file=sys.stderr)
