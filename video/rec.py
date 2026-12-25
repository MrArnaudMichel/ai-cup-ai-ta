"""Screen recorder for the demo: drives the Streamlit app with Playwright and records it with Chrome's screencast.

Each scene is saved as numbered JPEG frames with timestamps plus a list of named markers (clicks, replies done),
so the montage can map every on-screen action onto the moment it is said in the voice-over.
A fake cursor glides to each target before the real click, and text is typed character by character.
"""

import base64
import json
import os
import re
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

VIEW_W, VIEW_H, DPR = 1280, 720, 1.5  # frames are 1920x1080

CURSOR_JS = r"""
(() => {
  if (window.__fc) return;
  const install = () => {
    if (document.getElementById('__fc')) return;
    const c = document.createElement('div');
    c.id = '__fc';
    c.innerHTML = `<svg width="26" height="26" viewBox="0 0 26 26"><path d="M3 2 L3 21 L8.5 16.2 L12.2 24 L15.6 22.4 L11.9 14.8 L19 14.8 Z"
      fill="#1F1C3B" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>`;
    Object.assign(c.style, {position: 'fixed', left: '0px', top: '0px', zIndex: 2147483647, pointerEvents: 'none',
      transform: 'translate(640px, 420px)', willChange: 'transform'});
    document.documentElement.appendChild(c);
    window.__fcPos = window.__fcPos || [640, 420];
    c.style.transform = `translate(${window.__fcPos[0]}px, ${window.__fcPos[1]}px)`;
  };
  window.__fc = true;
  const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
  window.__moveCursor = (x, y, ms) => new Promise(res => {
    install();
    const c = document.getElementById('__fc');
    const [x0, y0] = window.__fcPos; const t0 = performance.now();
    const step = now => {
      const k = Math.min(1, (now - t0) / ms), e = ease(k);
      const cx = x0 + (x - x0) * e, cy = y0 + (y - y0) * e;
      c.style.transform = `translate(${cx}px, ${cy}px)`; window.__fcPos = [cx, cy];
      if (k < 1) requestAnimationFrame(step); else res();
    };
    requestAnimationFrame(step);
  });
  window.__ripple = (x, y) => {
    const r = document.createElement('div');
    Object.assign(r.style, {position: 'fixed', left: (x - 18) + 'px', top: (y - 18) + 'px', width: '36px', height: '36px',
      borderRadius: '50%', border: '3px solid #F0A030', zIndex: 2147483646, pointerEvents: 'none',
      transition: 'transform .45s ease-out, opacity .45s ease-out', transform: 'scale(.3)', opacity: '1'});
    document.documentElement.appendChild(r);
    requestAnimationFrame(() => { r.style.transform = 'scale(1.6)'; r.style.opacity = '0'; });
    setTimeout(() => r.remove(), 600);
  };
  document.addEventListener('DOMContentLoaded', install);
  if (document.readyState !== 'loading') install();
})();
"""


class Recorder:
    def __init__(self, page: Page, out: Path):
        self.page, self.out = page, out
        (out / "frames").mkdir(parents=True, exist_ok=True)
        self.frames: list[tuple[float, str]] = []
        self.marks: list[tuple[float, str]] = []
        self.t0 = None
        self._replies = 0
        self.cdp = page.context.new_cdp_session(page)
        self.cdp.on("Page.screencastFrame", self._on_frame)

    def _on_frame(self, ev):
        ts = ev["metadata"].get("timestamp") or time.time()
        name = f"{len(self.frames):06d}.jpg"
        (self.out / "frames" / name).write_bytes(base64.b64decode(ev["data"]))
        self.frames.append((ts, name))
        try:
            self.cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        except Exception:
            pass

    def start(self):
        self.t0 = time.time()
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92,
                                               "maxWidth": int(VIEW_W * DPR), "maxHeight": int(VIEW_H * DPR)})
        self.mark("start")

    def mark(self, name: str):
        self.marks.append((time.time(), name))
        print(f"  [{time.time() - self.t0:6.1f}s] {name}", flush=True)

    def stop(self):
        self.mark("end")
        self.idle(0.3)
        self.cdp.send("Page.stopScreencast")
        json.dump({"t0": self.t0, "frames": self.frames, "marks": self.marks}, open(self.out / "meta.json", "w"))

    # ------------------------------------------------------------ actions
    def idle(self, s: float):
        """Wait while keeping the event loop alive (frames keep arriving)."""
        self.page.wait_for_timeout(int(s * 1000))

    def cursor_to(self, locator, ms=650):
        locator.scroll_into_view_if_needed()
        b = locator.bounding_box()
        x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        self.page.evaluate("([x, y, ms]) => window.__moveCursor(x, y, ms)", [x - 4, y - 3, ms])
        return x, y

    def click(self, locator, mark=None, ms=650, pause=0.25):
        locator = locator.first
        locator.wait_for(state="visible", timeout=30000)
        x, y = self.cursor_to(locator, ms)
        self.idle(pause)
        self.page.evaluate("([x, y]) => window.__ripple(x, y)", [x, y])
        self._replies = self.replies()  # wait_reply waits for one more finished reply than this
        locator.click()
        if mark:
            self.mark(mark)
        self.idle(0.35)

    def replies(self):
        """Finished replies on the page: each gets its caption ("qwen3.5:9b · 4.0 s ...") once the run ends."""
        return self.page.get_by_text(re.compile(r" · \d+\.\d s( · output check: |$)")).count()

    def type(self, locator, text, mark=None, cps=24):
        self.click(locator)
        if mark:
            self.mark(mark)
        locator.first.press_sequentially(text, delay=1000 / cps)
        self.idle(0.3)

    def scroll_bottom(self):
        """Keep the newest message in view, as a user would while the reply streams in."""
        self.page.evaluate("""() => { let el = document.querySelector('[data-testid="stMainBlockContainer"]');
            while (el && el.scrollHeight <= el.clientHeight + 2) el = el.parentElement;
            el = el || document.scrollingElement; el.scrollTo({top: el.scrollHeight, behavior: 'smooth'}); }""")

    def scroll_top(self):
        self.page.evaluate("""() => { let el = document.querySelector('[data-testid="stMainBlockContainer"]');
            while (el && el.scrollHeight <= el.clientHeight + 2) el = el.parentElement;
            el = el || document.scrollingElement; el.scrollTo({top: 0, behavior: 'smooth'}); }""")

    def hover(self, locator, ms=650):
        """Cosmetic: a target that cannot be found is skipped instead of stopping the recording."""
        try:
            locator.first.wait_for(state="visible", timeout=5000)
            self.cursor_to(locator.first, ms)
        except Exception as e:
            print(f"  hover skipped: {type(e).__name__}", flush=True)

    def wait_reply(self, mark="reply_done", timeout=300, follow=True):
        """Wait until the reply is finished: its caption appears, and the chat input is enabled again.
        (More hints does not go through the chat input, so its disabled state alone is not enough.)"""
        box = self.page.locator('[data-testid="stChatInputTextArea"]').first
        deadline = time.time() + timeout
        while time.time() < deadline and (self.replies() <= self._replies or not box.is_enabled()):
            if follow:
                self.scroll_bottom()
            self.idle(0.25)
        self.idle(0.6)  # last rerun paints the Sources expander under the caption
        if follow:
            self.scroll_bottom()
        self.mark(mark)
        self.idle(0.4)


def open_browser(pw, url):
    browser = pw.chromium.launch(channel="chromium", args=["--hide-scrollbars", "--force-color-profile=srgb", f"--force-device-scale-factor={DPR}"])
    ctx = browser.new_context(viewport={"width": VIEW_W, "height": VIEW_H}, device_scale_factor=DPR)
    ctx.add_init_script(CURSOR_JS)
    page = ctx.new_page()
    page.goto(url, wait_until="networkidle")
    page.wait_for_selector('[data-testid="stChatInput"], [data-testid="stApp"]', timeout=60000)
    page.wait_for_timeout(1500)
    page.evaluate(CURSOR_JS)
    return browser, page


def run(scene_fn, name, url=None):
    url = url or os.environ.get("APP_URL", "http://127.0.0.1:8770")
    out = Path(__file__).parent / "screen" / name
    with sync_playwright() as pw:
        browser, page = open_browser(pw, url)
        rec = Recorder(page, out)
        rec.start()
        rec.idle(0.8)
        scene_fn(rec, page)
        rec.stop()
        browser.close()
    print(f"{name}: {len(rec.frames)} frames, {rec.marks[-1][0] - rec.t0:.1f}s")
