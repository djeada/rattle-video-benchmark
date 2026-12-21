"""Chart cards (1920x1080 PNG) drawn from results/summary.json. Run with the typer venv python (Pillow)."""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont

S = json.load(open("/home/USER/rattle_video/_work/results/summary.json"))
OUT = "/home/USER/rattle_video/build/cards"
os.makedirs(OUT, exist_ok=True)

W, H = 1920, 1080
BG, FG, MUTED, GRID = (24, 26, 27), (234, 234, 234), (139, 144, 150), (52, 55, 58)
RUSTC, RATTLE, GOOD, BAD = (232, 136, 72), (90, 180, 230), (120, 205, 130), (235, 110, 100)
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf"


def font(kind, size):
    return ImageFont.truetype(INTER % kind, size)


def mono(size, bold=False):
    return ImageFont.truetype(MONO % ("-Bold" if bold else ""), size)


def canvas(title, subtitle):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((110, 70), title, font=font("Bold", 62), fill=FG)
    d.text((110, 152), subtitle, font=font("Regular", 32), fill=MUTED)
    return img, d


def legend(d, x, y):
    for i, (name, col) in enumerate((("rustc 1.96", RUSTC), ("Rattle", RATTLE))):
        d.rounded_rectangle((x + i * 260, y, x + i * 260 + 34, y + 34), 6, fill=col)
        d.text((x + i * 260 + 50, y - 2), name, font=font("SemiBold", 32), fill=FG)


def footer(d, text="Same source file into both compilers. i7-12700KF. Rattle: unofficial community build of upstream commit 3237c14."):
    d.text((110, H - 70), text, font=font("Regular", 24), fill=MUTED)


def fmt_s(s):
    return f"{s * 1000:.0f} ms" if s < 1 else f"{s:.2f} s"


# ---------------------------------------------------------------- card 1: compile time vs size
def card_compile():
    img, d = canvas("Compile time, same source", "Quick (debug) build. Lower is better. Each pair is scaled to its own rustc bar.")
    legend(d, 1200, 100)
    fp = S["first_programs"]["word_frequency"]
    rows = [("66 lines", fp["rustc"] / 1000, fp["rattle"] / 1000)]
    for key in ("big30", "big100", "big300", "big1000"):
        g = S["generated"][key]
        rows.append((f"{g['lines']:,} lines", g["rustc_dev_s"], g["rattle_dev_s"]))
    x0, barw, top, rowh = 400, 1000, 250, 150
    for i, (label, a, b) in enumerate(rows):
        y = top + i * rowh
        d.text((110, y + 26), label, font=font("SemiBold", 34), fill=FG)
        d.rounded_rectangle((x0, y, x0 + barw, y + 52), 8, fill=RUSTC)
        d.text((x0 + 18, y + 6), fmt_s(a), font=mono(34, True), fill=(25, 25, 25))
        bw = max(10, int(barw * b / a))
        d.rounded_rectangle((x0, y + 62, x0 + bw, y + 114), 8, fill=RATTLE)
        d.text((x0 + bw + 16, y + 66), fmt_s(b), font=mono(34, True), fill=FG)
        d.text((x0 + barw + 40, y + 28), f"{a / b:.0f}x", font=font("Bold", 56), fill=GOOD)
    footer(d)
    img.save(f"{OUT}/compile.png")


# ---------------------------------------------------------------- card 2: run time
def card_runtime():
    P = S["perf"]
    img, d = canvas("Speed of the compiled programs", "Optimized build, rustc with overflow checks on like Rattle. Bar = Rattle's time. Line = rustc.")
    names = {"matmul": "matrix multiply", "hashmap": "hash map", "words": "word count", "collatz": "collatz", "sieve": "prime sieve",
             "sortu": "sort", "mandel": "mandelbrot", "fib": "fibonacci"}
    order = sorted(P, key=lambda p: -P[p]["rattle_vs_rustc_O3ovf"])
    x0, scale, top, rowh = 520, 880, 250, 92
    d.line((x0 + scale, top - 14, x0 + scale, top + rowh * len(order) - 10), fill=RUSTC, width=4)
    d.text((x0 + scale - 62, top - 52), "rustc", font=font("Bold", 28), fill=RUSTC)
    for i, p in enumerate(order):
        y = top + i * rowh
        r = P[p]["rattle_vs_rustc_O3ovf"]        # >1: Rattle faster
        rel = 1 / r
        d.text((110, y + 2), names[p], font=font("SemiBold", 32), fill=FG)
        d.text((110, y + 44), f"rustc {P[p]['rustc/O3+overflow-checks'] * 1000:.0f} ms", font=mono(22), fill=MUTED)
        end = x0 + int(scale * rel)
        d.rounded_rectangle((x0, y + 4, end, y + 64), 8, fill=RATTLE)
        d.text((x0 + 14, y + 14), f"{P[p]['rattle/O3'] * 1000:.0f} ms", font=mono(30, True), fill=(20, 20, 20))
        if r >= 1.1:
            txt, col = f"{r:.1f}x faster", GOOD
        elif r <= 0.95:
            txt, col = f"rustc {(1 - r) * 100:.0f}% faster", BAD
        else:
            txt, col = "about even", MUTED
        d.text((max(end, x0 + scale) + 22, y + 10), txt, font=font("Bold", 36), fill=col)
    footer(d)
    img.save(f"{OUT}/runtime.png")


# ---------------------------------------------------------------- card 3: summary
def card_summary(hl=None, name="summary"):
    img, d = canvas("Rattle vs rustc: the scorecard", "What I measured on one machine. Research preview, not for production.")
    fp = S["first_programs"]
    inc = S["incremental"]["300"]
    big = S["generated"]["big300"]
    edge = S["edge"]
    P = S["perf"]
    faster = sum(1 for p in P.values() if p["rattle_vs_rustc_O3ovf"] >= 1.1)
    slower = sum(1 for p in P.values() if p["rattle_vs_rustc_O3ovf"] <= 0.95)
    even = len(P) - faster - slower
    rows = [
        ("Compile speed", f"{fp['ratio_dev_median']:.1f}x faster on small programs, {big['ratio']:.0f}x on 16,500 lines", GOOD, "the promise holds"),
        ("Edit to binary", f"{inc['rattle']['median_ms']:.0f} ms (rustc: {inc['rustc']['median_ms']:.0f} ms)", GOOD, "README says under 100 ms"),
        ("Program speed", f"faster on {faster}, even on {even}, slower on {slower} of 8", RATTLE, "competitive, not magic"),
        ("Proofs", "unproven index refused; with a contract it verifies in 2 s", GOOD, "small cases only"),
        ("Edge cases", f"{len(edge['identical'])} identical, {len(edge['crash_differs'])} crash differently, {len(edge['no_build'])} do not compile", BAD, "static mut, union, processes"),
    ]
    y = 250
    boxes = []
    for i, (rname, value, col, note) in enumerate(rows):
        d.rounded_rectangle((110, y, 1810, y + 128), 14, fill=(33, 36, 38))
        d.rounded_rectangle((110, y, 126, y + 128), 6, fill=col)
        d.text((160, y + 18), rname, font=font("Bold", 40), fill=FG)
        d.text((160, y + 74), note, font=font("Regular", 28), fill=MUTED)
        d.text((620, y + 38), value, font=font("SemiBold", 40), fill=FG)
        boxes.append((110, y, 1810, y + 128))
        y += 148
    footer(d)
    if hl:
        img = img.convert("RGBA")
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for i, b in enumerate(boxes):
            if i in hl:
                od.rounded_rectangle(b, 14, outline=(255, 214, 10, 255), width=5)
            else:
                od.rounded_rectangle(b, 14, fill=(24, 26, 27, 165))
        img = Image.alpha_composite(img, ov).convert("RGB")
    img.save(f"{OUT}/{name}.png")


# ---------------------------------------------------------------- card 4: quick build vs its own optimized build
def card_quick():
    P = S["perf"]
    fp = S["first_programs"]
    img, d = canvas("The quick build still runs fast", "How much slower the program is, compared with the same compiler's optimized build.")
    names = {"matmul": "matrix multiply", "hashmap": "hash map", "words": "word count", "collatz": "collatz", "sieve": "prime sieve",
             "sortu": "sort", "mandel": "mandelbrot", "fib": "fibonacci"}
    order = sorted(P, key=lambda p: P[p]["rattle/dev"] / P[p]["rattle/O3"])
    x0, scale, top, rowh = 470, 62, 270, 76          # 62 px per 1x
    for k in (1, 5, 10, 15, 20):
        d.line((x0 + (k - 1) * scale * 1.0 * 1, top - 14, x0 + (k - 1) * scale, top + rowh * len(order)), fill=GRID, width=2)
        d.text((x0 + (k - 1) * scale - 14, top - 52), f"{k}x", font=font("Regular", 26), fill=MUTED)
    for i, p in enumerate(order):
        y = top + i * rowh
        rt = P[p]["rattle/dev"] / P[p]["rattle/O3"]
        rs = P[p]["rustc/debug"] / P[p]["rustc/O3+overflow-checks"]
        d.text((110, y + 8), names[p], font=font("SemiBold", 30), fill=FG)
        d.rounded_rectangle((x0, y + 2, x0 + max(6, int((rs - 1) * scale)), y + 30), 5, fill=RUSTC)
        d.text((x0 + int((rs - 1) * scale) + 12, y - 2), f"{rs:.1f}x", font=mono(24, True), fill=RUSTC)
        d.rounded_rectangle((x0, y + 34, x0 + max(6, int((rt - 1) * scale)), y + 62), 5, fill=RATTLE)
        d.text((x0 + int((rt - 1) * scale) + 12, y + 30), f"{rt:.1f}x", font=mono(24, True), fill=RATTLE)
    legend(d, 1230, 330)
    d.text((110, 930), f"Compile time of the optimized build, median of {fp['count']} programs:  rustc {fp['rustc_O3_ms_median']:.0f} ms   |   Rattle {fp['rattle_O3_ms_median']:.0f} ms",
           font=font("SemiBold", 34), fill=FG)
    footer(d)
    img.save(f"{OUT}/quick.png")


# ---------------------------------------------------------------- card 5: disclosure
def card_disclosure():
    img, d = canvas("About the binary used in this video", "Please read this part.")
    lines = [
        ("Anthropic publishes no Rattle binary.", "No releases on the GitHub page. Source only.", BAD),
        ("Building it yourself is heavy.", "README: four to six hours and 32 GiB of memory.", MUTED),
        ("This video uses an unofficial community build.", "github.com/mikamika06/rattleup, built from upstream commit 3237c14 (per its BUILD-INFO).", RATTLE),
        ("I did not build it myself.", "Every number belongs to that binary, measured on one machine (i7-12700KF).", MUTED),
        ("It ran in a sandbox.", "No network, read-only system, memory capped. Links are in the description.", GOOD),
    ]
    y = 250
    for head, sub, col in lines:
        d.rounded_rectangle((110, y, 1810, y + 128), 14, fill=(33, 36, 38))
        d.rounded_rectangle((110, y, 126, y + 128), 6, fill=col)
        d.text((160, y + 16), head, font=font("Bold", 40), fill=FG)
        d.text((160, y + 76), sub, font=font("Regular", 28), fill=MUTED)
        y += 148
    img.save(f"{OUT}/disclosure.png")


if __name__ == "__main__":
    card_compile(); card_runtime(); card_summary(); card_quick(); card_disclosure()
    for k, hl in {"s_hl_compile": [0], "s_hl_edit": [0, 1], "s_hl_prog": [2], "s_hl_proofs": [3], "s_hl_edge": [4]}.items():
        card_summary(hl, k)
    print(os.listdir(OUT))
