"""Fun overlay for the first GitHub shot: the penguin mascot (imported read-only from the Type-Simulator checkout)
dances in the page margin, hops to point at the repo name and the star count as the narration says them, and
labels pop up next to what it points at. Frame coordinates are 1920x1080 (the wide shot is the 3840x2160 page / 2)."""
import math
import sys

sys.path.insert(0, "/home/USER/my_repos/Type-Simulator/src")
from PIL import Image, ImageDraw, ImageFont
from type_simulator.reel.mascot import PIVOT_Y, Mascot, Stop, draw_penguin

INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
YELLOW = (255, 214, 10)
H = 170  # penguin height in pixels

# things the penguin points at, in original screenshot pixels (3840x2160); the camera moves, so they are mapped each frame
BREADCRUMB_O = (36, 170, 326, 226)
TITLE_O = (696, 372, 998, 440)
STARS_O = (2908, 366, 3142, 440)


def _pop(dt, dur=0.28):
    """Overshoot easing 0..1..: grows past 1 and settles."""
    if dt <= 0:
        return 0.0
    x = min(1.0, dt / dur)
    c1, c3 = 1.9, 2.9
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def make(cues, dur, keys):
    """cues: seconds from the start of the shot: anthropic, called, syntax. keys: the camera's keyframes (as for
    kenburns), so rings and labels stay on their targets. Returns overlay(frame, t) -> frame."""
    def box_at(t):
        u = min(1.0, max(0.0, t / dur))
        for (ta, ba), (tb, bb) in zip(keys[:-1], keys[1:]):
            if ta <= u <= tb:
                w = 0.0 if tb == ta else (u - ta) / (tb - ta)
                w = w * w * (3 - 2 * w)
                return tuple(a + (b - a) * w for a, b in zip(ba, bb))
        return keys[-1][1]

    def to_frame(rect, t):
        x0, y0, x1, y1 = box_at(t)
        sx, sy = 1920 / (x1 - x0), 1080 / (y1 - y0)
        return ((rect[0] - x0) * sx, (rect[1] - y0) * sy, (rect[2] - x0) * sx, (rect[3] - y0) * sy)

    mid = dur * 0.55
    BREADCRUMB, TITLE, STARS = (to_frame(r, mid) for r in (BREADCRUMB_O, TITLE_O, STARS_O))
    stops = [
        Stop(0.0, 190, 985),
        Stop(cues["anthropic"], 215, 450, target=BREADCRUMB, until=cues["called"] - 0.2, mood="note"),
        Stop(cues["called"], 310, 470, target=TITLE, until=cues["syntax"] - 0.2, mood="good"),
        Stop(cues["syntax"], 1745, 370, target=STARS, mood="good"),
    ]
    mascot = Mascot(H, stops, accent=(145, 217, 95))
    f_bold = ImageFont.truetype(INTER % "Bold", 34)
    f_label = ImageFont.truetype(INTER % "ExtraBold", 30)

    def outline(d, rect, t0, t, t1=None):
        if t < t0 or (t1 is not None and t > t1):
            return
        k = _pop(t - t0, 0.22)
        pad = 8 + 10 * max(0.0, 1 - (t - t0) / 0.5)          # shrinks in, like a focus ring
        x0, y0, x1, y1 = rect
        d.rounded_rectangle((x0 - pad * k, y0 - pad * k, x1 + pad * k, y1 + pad * k), 10, outline=YELLOW + (255,), width=4)

    def pill(layer, text, x, y, t0, t, color, ink=(25, 25, 25)):
        if t < t0:
            return
        k = max(0.05, _pop(t - t0))
        d0 = ImageDraw.Draw(layer)
        w = d0.textlength(text, font=f_label) + 36
        h = 48
        pl = Image.new("RGBA", (int(w) + 8, h + 8), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pl)
        pd.rounded_rectangle((4, 4, 4 + w, 4 + h), 24, fill=color + (255,), outline=(255, 255, 255, 255), width=3)
        pd.text((4 + 18, 4 + 6), text, font=f_label, fill=ink + (255,))
        pl = pl.resize((max(1, int(pl.width * k)), max(1, int(pl.height * k))), Image.LANCZOS)
        layer.alpha_composite(pl, (int(x - pl.width / 2), int(y - pl.height / 2)))

    def bubble(layer, text, cx, bottom, t0, t1, t):
        if t < t0 or t > t1:
            return
        k = max(0.05, _pop(t - t0)) * (1 - max(0.0, (t - (t1 - 0.25)) / 0.25))
        if k <= 0.02:
            return
        d0 = ImageDraw.Draw(layer)
        w = d0.textlength(text, font=f_bold) + 44
        h = 66
        bl = Image.new("RGBA", (int(w) + 12, h + 40), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl)
        bd.rounded_rectangle((6, 6, 6 + w, 6 + h), 22, fill=(255, 255, 255, 255), outline=(25, 25, 25, 255), width=4)
        bd.polygon([(34, 6 + h - 2), (62, 6 + h - 2), (30, 6 + h + 28)], fill=(255, 255, 255, 255), outline=(25, 25, 25, 255))
        bd.line([(36, 6 + h - 1), (60, 6 + h - 1)], fill=(255, 255, 255, 255), width=5)
        bd.text((6 + 22, 6 + 13), text, font=f_bold, fill=(25, 25, 25, 255))
        bl = bl.resize((max(1, int(bl.width * k)), max(1, int(bl.height * k))), Image.LANCZOS)
        layer.alpha_composite(bl, (int(cx - 30 * k), int(bottom - bl.height)))

    def overlay(frame, t):
        base = frame.convert("RGBA")
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        # focus rings on what the penguin points at, then labels
        outline(d, to_frame(BREADCRUMB_O, t), cues["anthropic"] + 0.25, t, cues["called"] - 0.1)
        outline(d, to_frame(TITLE_O, t), cues["called"] + 0.25, t, cues["syntax"] - 0.1)
        outline(d, to_frame(STARS_O, t), cues["syntax"] + 0.25, t)
        tx = to_frame(TITLE_O, t)
        if t < cues["syntax"] + 0.3:
            pill(layer, "NEW", tx[2] + 70, (tx[1] + tx[3]) / 2, cues["called"] + 0.45, t, YELLOW)
        st = to_frame(STARS_O, t)
        pill(layer, "25.4k stars", (st[0] + st[2]) / 2 - 20, st[3] + 48, cues["syntax"] + 0.45, t, (120, 205, 130))
        # the penguin, fading out near the end of the shot
        x, y, pose = mascot.state(t)
        bubble(layer, "A new language from Anthropic?!", x + 40, y - 0.78 * H * 1.5, 0.7, cues["anthropic"] + 1.1, t)
        sprite = draw_penguin(H, pose, accent=mascot.accent)
        fade = max(0.0, min(1.0, (dur - t) / 0.45))
        if fade < 1.0:
            sprite.putalpha(sprite.getchannel("A").point(lambda a: int(a * fade)))
        side = sprite.width
        px, py = round(x - side / 2), round(y - side * PIVOT_Y)
        layer.alpha_composite(sprite, (px, py)) if 0 <= px and 0 <= py and px + side <= layer.width and py + side <= layer.height else _clipped(layer, sprite, px, py)
        return Image.alpha_composite(base, layer).convert("RGB")

    return overlay


def _clipped(layer, sprite, px, py):
    cx0, cy0 = max(0, -px), max(0, -py)
    cx1, cy1 = min(sprite.width, layer.width - px), min(sprite.height, layer.height - py)
    if cx1 > cx0 and cy1 > cy0:
        layer.alpha_composite(sprite.crop((cx0, cy0, cx1, cy1)), (px + cx0, py + cy0))
