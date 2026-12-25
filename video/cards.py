"""Insert visuals in the slide style of the CE7024 brief: white slide, violet label, serif title, lavender cards,
numbered dots, thin footer. Each card is a list of states (0..n elements revealed), rendered at 1920x1080 and
shown in the slide frame of the layout. The montage reveals one element per cue word.
"""

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
INK = (31, 28, 59); VIO = (91, 68, 203); ORA = (240, 160, 48); GREY = (107, 104, 128)
LAV = (241, 239, 250); VIO2 = (139, 127, 214); GREEN = (30, 140, 110); RED = (200, 66, 63); WHITE = (255, 255, 255)
SW, SH = 1920, 1080
FOOTER = "CE6102 · Homework 8 · Guided AI TA"

FONTS = {
    "title": "/usr/share/fonts/google-crosextra-caladea-fonts/Caladea-Bold.ttf",
    "body": "/usr/share/fonts/google-carlito-fonts/Carlito-Regular.ttf",
    "bodyb": "/usr/share/fonts/google-carlito-fonts/Carlito-Bold.ttf",
    "mono": "/usr/share/fonts/jetbrains-mono-fonts/JetBrainsMono-Medium.otf",
    "monob": "/usr/share/fonts/jetbrains-mono-fonts/JetBrainsMono-Bold.otf",
    "semi": str(HERE / "fonts" / "Inter-SemiBold.ttf"),
}


@lru_cache(None)
def F(kind, size):
    return ImageFont.truetype(FONTS[kind], size)


def base(label, title, page):
    im = Image.new("RGB", (SW, SH), WHITE)
    d = ImageDraw.Draw(im)
    d.text((190, 150), label, font=F("bodyb", 30), fill=VIO)
    d.text((190, 196), title, font=F("title", 84), fill=INK)
    d.line((190, 1000, 1730, 1000), fill=(225, 222, 235), width=2)
    d.text((190, 1012), FOOTER, font=F("body", 26), fill=GREY)
    pg = f"{page}"
    d.text((1730 - d.textlength(pg, font=F("body", 26)), 1012), pg, font=F("body", 26), fill=GREY)
    return im


def box(d, x, y, w, h, fill=LAV, outline=None, width=4, r=22):
    d.rounded_rectangle((x, y, x + w, y + h), radius=r, fill=fill, outline=outline, width=width if outline else 0)


def dot(d, cx, cy, n, col, r=36):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    s = str(n)
    d.text((cx, cy + 2), s, font=F("bodyb", 40), fill=WHITE, anchor="mm")


def wrap(d, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) > width and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def text_block(d, x, y, text, font, fill, width, lh):
    for i, ln in enumerate(wrap(d, text, font, width)):
        d.text((x, y + i * lh), ln, font=font, fill=fill)


def arrow(d, x0, y, x1, col=INK, w=5):
    d.line((x0, y, x1 - 14, y), fill=col, width=w)
    d.polygon([(x1, y), (x1 - 20, y - 12), (x1 - 20, y + 12)], fill=col)


def states(draw_fn, n):
    """Render the card with 0..n elements visible."""
    return [draw_fn(k) for k in range(n + 1)]


# ------------------------------------------------------------------ cards
def principles():
    items = [("Your idea first", "it asks what you think and what you have tried", VIO),
             ("One hint at a time", "direction, then a specific hint, then a short example", ORA),
             ("Never the full solution", "the code checks every reply", RED)]

    def draw(k):
        im = base("01 · A GENERAL AI TA", "The student does the thinking", 2); d = ImageDraw.Draw(im)
        d.text((190, 330), "Runs locally:  Qwen 3.5 9B  ·  Ollama  ·  Streamlit", font=F("mono", 34), fill=GREY)
        for i, (t, s, c) in enumerate(items[:k]):
            x = 190 + i * 520
            box(d, x, 450, 480, 400)
            dot(d, x + 80, 540, i + 1, c)
            text_block(d, x + 50, 620, t, F("bodyb", 46), INK, 400, 54)
            text_block(d, x + 50, 740, s, F("body", 34), GREY, 400, 42)
        return im
    return states(draw, len(items))


def rag():
    docs = ["Official evaluation kit (Chinese)", "Official dataset supplement (Chinese)", "English summary I wrote"]
    steps = [("Split by Markdown heading", "66 passages"), ("TF-IDF, character n-grams", "English and Chinese"),
             ("4 closest passages", "cited as [id], checked by code")]

    def draw(k):
        im = base("02 · PROJECTS & RAG", "AI CUP template: documents for RAG", 4); d = ImageDraw.Draw(im)
        if k >= 1:
            for i, t in enumerate(docs):
                col = GREEN if i == 2 else VIO2
                box(d, 190, 360 + i * 150, 680, 120, fill=WHITE, outline=col)
                d.text((230, 398 + i * 150), t, font=F("bodyb", 38), fill=INK)
        if k >= 2:
            text_block(d, 190, 820, "English questions cannot match Chinese text with TF-IDF: hence the English summary.",
                       F("body", 32), RED, 680, 40)
        for i, (t, s_) in enumerate(steps[:max(0, k - 2)]):
            y = 360 + i * 190
            arrow(d, 890, y + 75, 990)
            box(d, 1010, y, 720, 150)
            d.text((1050, y + 26), t, font=F("bodyb", 40), fill=INK)
            d.text((1050, y + 86), s_, font=F("body", 34), fill=GREY)
        return im
    return states(draw, 5)


def tiers():
    rows = [("Direction", "where to look · no technique, no code", VIO, "0 lines"),
            ("Specific hint", "one concrete technique · no code", ORA, "0 lines"),
            ("Short example", "a few lines · never the whole solution", GREEN, "≤ 10 lines")]

    def draw(k):
        im = base("04 · HINT TIERS", "One tier at a time", 6); d = ImageDraw.Draw(im)
        for i, (t, s_, c, lim) in enumerate(rows[:k]):
            x, y = 190 + i * 130, 760 - i * 190
            box(d, x, y, 930, 140)
            dot(d, x + 75, y + 70, i + 1, c)
            d.text((x + 140, y + 22), t, font=F("bodyb", 46), fill=INK)
            d.text((x + 140, y + 82), s_, font=F("body", 32), fill=GREY)
            d.text((x + 905, y + 26), lim, font=F("monob", 30), fill=c, anchor="ra")
            if i >= 1:
                d.text((x + 950, y + 150), "↑ More hints", font=F("monob", 30), fill=ORA)
        if k >= 4:
            box(d, 1390, 760, 340, 140, fill=WHITE, outline=INK)
            d.text((1560, 790), "New question", font=F("bodyb", 38), fill=INK, anchor="ma")
            d.text((1560, 840), "back to tier 1", font=F("body", 32), fill=GREY, anchor="ma")
        return im
    return states(draw, 4)


def check():
    rules = ["more than 10 lines of code", "a complete function or class", "long code outside a code block",
             "a copy of an earlier hint", "an invented citation"]

    def draw(k):
        im = base("05 · OUTPUT CHECK", "Every reply is checked by code", 8); d = ImageDraw.Draw(im)
        d.text((190, 340), "Blocked if the reply has:", font=F("bodyb", 40), fill=INK)
        for i, r in enumerate(rules[:k]):
            y = 420 + i * 92
            box(d, 190, y, 820, 74, r=16)
            d.text((225, y + 14), "✕", font=F("monob", 38), fill=RED)
            d.text((285, y + 16), r, font=F("body", 38), fill=INK)
        if k >= 7:
            flow = [("Blocked", RED), ("Rewrite as a hint", VIO), ("2 times", ORA), ("Code removed", INK)]
            for i, (t, c) in enumerate(flow):
                y = 420 + i * 125
                box(d, 1180, y, 550, 95, fill=WHITE, outline=c)
                d.text((1455, y + 26), t, font=F("bodyb", 38), fill=c, anchor="ma")
                if i < 3:
                    d.line((1455, y + 95, 1455, y + 125), fill=INK, width=4)
        if k >= 6:
            d.text((190, 900), "Code stays hidden while the reply streams.", font=F("body", 34), fill=GREY)
        return im
    return states(draw, 7)


def recap():
    items = [("Prompt + 4 example dialogues", "set the guiding behaviour", VIO),
             ("RAG", "brings the official rules", GREEN),
             ("Hints", "up one tier at a time", ORA),
             ("Output check", "blocks full solutions", RED),
             ("Log", "records everything, cannot be edited", INK)]

    def draw(k):
        im = base("07 · SUMMARY", "A general AI TA, tested on AI CUP", 14); d = ImageDraw.Draw(im)
        for i, (t, s, c) in enumerate(items[:k]):
            y = 350 + i * 118
            box(d, 190, y, 1540, 100, r=18)
            d.rounded_rectangle((190, y, 206, y + 100), radius=6, fill=c)
            d.text((250, y + 26), t, font=F("bodyb", 44), fill=INK)
            d.text((900, y + 32), s, font=F("body", 38), fill=GREY)
            d.text((1690, y + 22), "✓", font=F("monob", 46), fill=GREEN, anchor="ra")
        return im
    return states(draw, len(items))


def terminal(label, title, page, lines, reveal):
    """A light terminal window; `lines` are (text, colour) and `reveal` lists how many lines each state shows."""
    def draw(k):
        im = base(label, title, page); d = ImageDraw.Draw(im)
        box(d, 190, 330, 1540, 640, fill=(250, 249, 253), outline=INK, width=4, r=18)
        d.rounded_rectangle((190, 330, 1730, 390), radius=18, fill=LAV)
        d.rectangle((194, 370, 1726, 390), fill=LAV)
        for j, c in enumerate([RED, ORA, GREEN]):
            d.ellipse((222 + j * 38, 348, 244 + j * 38, 370), fill=c)
        y = 420
        for t, c in lines[:reveal[k]]:
            indent = t[: len(t) - len(t.lstrip())]  # keep code indentation (wrap() splits on spaces)
            pad = d.textlength(indent, font=F("mono", 27))
            for ln in wrap(d, t, F("mono", 27), 1460 - pad) or [""]:
                d.text((225 + pad, y), ln, font=F("mono", 27), fill=c)
                y += 38
        return im
    return [draw(k) for k in range(len(reveal))]


def build(out_dir: Path, terminals: dict):
    out_dir.mkdir(parents=True, exist_ok=True)
    cards = {"principles": principles(), "rag": rag(), "tiers": tiers(), "check": check(), "recap": recap()}
    for name, spec in terminals.items():
        cards[name] = terminal(*spec)
    for name, sts in cards.items():
        for k, im in enumerate(sts):
            im.save(out_dir / f"{name}_{k}.png")
    return {n: len(s) for n, s in cards.items()}


if __name__ == "__main__":
    print(build(HERE / "cards", {}))
