#!/usr/bin/env python
"""Build the Rattle video from the recorded take.
usage: build.py plan | render [--force] [scene ...] | assemble
Run with /home/USER/rattle_video/.venv/bin/python."""
import json
import os
import re
import sys

sys.path.insert(0, "/home/USER/rattle_video/tools")
import numpy as np
import vid
from PIL import Image, ImageDraw, ImageFont

HOME = "/home/USER/rattle_video"
B = f"{HOME}/build"
CARDS, GH, WORK = f"{B}/cards", f"{B}/github", f"{B}/work"
os.makedirs(WORK, exist_ok=True)
os.makedirs(f"{WORK}/cache", exist_ok=True)
SR, FPS = vid.SR, vid.FPS
TAKE = f"{HOME}/take/take8.mp3"

# ------------------------------------------------------------------ transcript words
_words = [w for s in json.load(open(f"{HOME}/take/take8.json"))["segments"] for w in s["words"]]


def norm(w):
    return re.sub(r"^[^0-9a-z]+|[^0-9a-z]+$", "", w.lower())


TOK = [(norm(w["w"]), w["s"], w["e"]) for w in _words]


def A(tokens, after=0.0, ctx=False):
    """Original-time start of the first occurrence of the token sequence at or after `after`."""
    toks = []
    for t in tokens:                      # Whisper writes "2.3" as two words "2" "3"
        toks += t.lower().split(".") if re.fullmatch(r"\d+\.\d+", t) else [t.lower()]
    for i in range(len(TOK) - len(toks) + 1):
        if TOK[i][1] >= after - 0.01 and [TOK[i + k][0] for k in range(len(toks))] == toks:
            return TOK[i][1]
    raise SystemExit(f"anchor not found: {tokens} after {after}")


# ------------------------------------------------------------------ gap cutting
CAP = 0.7            # longest pause kept between phrases
SCENE_KEEP = 1.3     # pause kept between scenes
SCENE_GAPS = [76.0, 220.0, 299.0, 520.0, 649.0, 766.0]   # a time inside each scene gap (original take)
HOLDS = {}           # original time -> pause to keep (screen needs time)
REMOVE = [("But", 389.8, 394.0)]   # sentence removed: 'But for all the 8 programs, Rattle was clearly the winner.'
x = vid.decode(TAKE)
T = len(x) / SR
sil = vid.find_silences(x, SR, -42.0, min_len=0.30)


def plan_cuts():
    internal = [list(s) for s in sil if s[0] > 0.01 and s[1] < T - 0.05]
    # merge the silences around removed sentences
    for name, r0, r1 in REMOVE:
        a = next(i for i, (s, e) in enumerate(internal) if s <= r0 <= e + 0.8 and e >= r0 - 0.8)
        b = next(i for i, (s, e) in enumerate(internal) if i >= a and s >= r1 - 0.8 and e >= r1 - 0.2)
        internal[a] = [internal[a][0], internal[b][1]]
        del internal[a + 1:b + 1]
    lead = sil[0][1] if sil and sil[0][0] < 0.01 else 0.0
    tail0 = sil[-1][0] if sil and sil[-1][1] >= T - 0.05 else T
    pieces, mapping, gaps = [], [], []
    pos, tnew = max(0.0, lead - 0.35), 0.0
    for s, e in internal:
        L = e - s
        keep = min(L, CAP)
        for g in SCENE_GAPS:
            if s - 0.05 <= g <= e + 0.05:
                keep = min(L, SCENE_KEEP)
        for ht, hk in HOLDS.items():
            if s - 0.05 <= ht <= e + 0.05:
                keep = min(L, max(keep, hk))
        if any(r0 - 0.9 <= s and e <= r1 + 0.9 and e - s > 1.0 for _, r0, r1 in REMOVE) and L > 2.0:
            keep = min(L, 0.8)
        half = keep / 2
        seg = x[int(pos * SR):int((s + half) * SR)]
        mapping.append((pos, s + half, tnew))
        pieces.append(seg)
        tnew += len(seg) / SR
        gaps.append((s, e, tnew, keep))
        pos = e - half
    end = min(T, tail0 + 1.0)
    seg = x[int(pos * SR):int(end * SR)]
    mapping.append((pos, end, tnew))
    pieces.append(seg)
    y = np.concatenate(pieces)
    return y, mapping, gaps


y, MAP, GAPS = plan_cuts()
TOTAL = len(y) / SR


def R(t):
    """Original take time -> time in the shortened narration."""
    best = None
    for o0, o1, n0 in MAP:
        if o0 <= t <= o1:
            return n0 + (t - o0)
        for edge, val in ((o0, n0), (o1, n0 + (o1 - o0))):
            d = abs(t - edge)
            if best is None or d < best[0]:
                best = (d, val)
    return best[1]


SCENE_NAMES = ["Intro", "Compile speed", "Incremental builds", "Speed of the programs", "Proofs", "Weird things", "Verdict"]
BND = [0.0]
for g in SCENE_GAPS:
    s, e, tn, k = next(gp for gp in GAPS if gp[0] - 0.05 <= g <= gp[1] + 0.05)
    BND.append(tn)
BND.append(TOTAL)


def fr(t):
    return round(t * FPS)


def secs(t0, t1):
    return (fr(t1) - fr(t0)) / FPS


# ------------------------------------------------------------------ pictures
def make_caption(path, text):
    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 38)
    w = d.textlength(text, font=f)
    x0 = (1920 - w) / 2
    d.rounded_rectangle((x0 - 36, 850, x0 + w + 36, 940), 16, fill=(33, 36, 38, 235), outline=(255, 214, 10, 255), width=3)
    d.text((x0, 870), text, font=f, fill=(240, 240, 240, 255))
    img.save(path)


def hl_variant(src, rects, dst, color=(255, 214, 10), dim=0):
    img = Image.open(src).convert("RGBA")
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for r in rects:
        od.rounded_rectangle(r, 16, fill=color + (60,), outline=color + (255,), width=6)
    Image.alpha_composite(img, ov).convert("RGB").save(dst)
    return dst


def prep_pictures():
    g = f"{GH}/goals_c.png"
    make_caption(f"{WORK}/caption_big.png", "big.rs: 300 generated modules, 16,509 lines. Made by a script, not by hand.")
    pics = {
        "g_plain": g,
        "g_corr": hl_variant(g, [(814, 1392, 2466, 1558)], f"{WORK}/g_corr.png"),
        "g_fast": hl_variant(g, [(814, 1544, 2466, 1662)], f"{WORK}/g_fast.png"),
        "g_bin": hl_variant(g, [(814, 1648, 2466, 1814)], f"{WORK}/g_bin.png"),
        "g_warn": hl_variant(g, [(760, 1005, 2470, 1300)], f"{WORK}/g_warn.png"),
        "unproved": hl_variant(f"{GH}/readme-unproved.png", [(1215, 1755, 3275, 1870)], f"{WORK}/unproved_hl.png"),
    }
    return pics


# ------------------------------------------------------------------ scene plans
def scene_plans():
    """Returns {scene_index: [shot, ...]}; a shot is a dict with kind and t0/t1 (shortened-narration time)."""
    S = BND
    P = {i: [] for i in range(7)}

    # ---- 1: GitHub intro
    t_a, t_b = R(A(["its", "syntax"], 0)) if False else R(14.8), None
    o_goals = A(["but", "its", "also"], 8) if False else 15.0
    t_goals = R(o_goals)
    fx = {"anthropic": R(A(["anthropic"], 0)) - S[0], "called": R(A(["called"], 3)) - S[0], "syntax": R(A(["syntax"], 6)) - S[0]}
    P[0].append(dict(kind="ken", name="s1a", t0=S[0], t1=t_goals, src="top", fx=fx,
                     keys=[(0, (0, 0, 3840, 2160)), (1, (96, 54, 3744, 2106))], fade_in=0.3))
    box_b = (650, 1091, 2550, 2160)
    box_w = (650, 900, 2550, 1969)
    o_warn = A(["research", "preview"], 50)
    t0, t1 = t_goals, S[1]
    f = lambda o: min(1.0, max(0.0, (R(o) - t0) / (t1 - t0)))
    P[0].append(dict(kind="ken", name="s1b", t0=t0, t1=t1, src="goals",
                     variants=[(0.0, "g_plain"), (R(A(["function", "can", "carry"], 14)) - t0, "g_corr"),
                               (R(A(["huge", "claims"], 25)) - t0, "g_fast"),
                               (R(A(["optimized", "code"], 44)) - t0, "g_bin"),
                               (R(o_warn) - t0, "g_warn")],
                     keys=[(0, box_b), (f(o_warn) - 0.04, box_b), (f(o_warn) + 0.03, box_w), (1, box_w)], fade_out=0.4))

    # ---- 2: compile speed (terminal + card)
    t0, t1 = S[1], S[2]
    t_card = R(A(["the", "gap", "seems"], 195))
    o = {k: v for k, v in dict(
        c1=A(["66"], 80) - 1.9, c2=A(["both", "of", "them"], 100) - 2.5, c3=A(["rattle", "got", "compiled"], 104) - 2.0,
        h1=A(["about", "75"], 100) + 0.1, h2=A(["15", "milliseconds"], 108),
        c4=A(["use", "an"], 146) + 0.3, c5=A(["eighth"], 153) - 2.3, h3=A(["2.3", "seconds"], 150) + 0.3, h4=A(["eighth"], 153),
        c6=A(["that", "means"], 160) + 0.3, c7=A(["size", "in", "bytes"], 175) - 1.8).items()}
    cues = {"cmd1": R(o["c1"]) - t0, "cmd2": R(o["c2"]) - t0, "cmd3": R(o["c3"]) - t0, "cmd4": R(o["c4"]) - t0, "cmd5": R(o["c5"]) - t0,
            "cmd6": R(o["c6"]) - t0, "cmd7": R(o["c7"]) - t0, "hl1": R(o["h1"]) - t0, "hl2": R(o["h2"]) - t0, "hl3": R(o["h3"]) - t0,
            "hl4": R(o["h4"]) - t0}
    P[1].append(dict(kind="typer", name="s2a", t0=t0, t1=t_card, session="s1", cues=cues, preroll=0, fade_in=0.4,
                     highlights=[r"2:real\s+(\S+ s)|note|rustc", r"3:real\s+(\S+ s)|good|Rattle", r"4:real\s+(\S+ s)|note|rustc",
                                 r"5:real\s+(\S+ s)|good|Rattle"],
                     overlays=[("caption_big", R(A(["use", "an"], 146)) - t0 - 0.2, R(A(["eighth"], 153) + 7.5) - t0)]))
    P[1].append(dict(kind="ken", name="s2b", t0=t_card, t1=t1, src="card:compile", keys=[(0, (0, 0, 1920, 1080)), (1, (40, 22, 1880, 1058))], fade_out=0.4))

    # ---- 3: incremental
    t0, t1 = S[2], S[3]
    cues = {"cmd1": R(A(["small", "loop"], 230) - 0.2) - t0}
    P[2].append(dict(kind="typer", name="s3", t0=t0, t1=t1, session="s2", cues=cues, preroll=0, fade_in=0.4, fade_out=0.4, highlights=[]))

    # ---- 4: program speed
    t0, t1 = S[3], S[4]
    t_card1 = R(A(["faster", "on", "3"], 385))
    t_card2 = R(A(["one", "more", "thing"], 470))
    o_mm = A(["matrix", "multiply"], 360)
    o_fb = A(["fibonacci"], 370)
    o_flag1 = A(["full", "optimization"], 322)
    o_flag2 = A(["overflow", "checks"], 340)
    o_r2 = A(["about", "70"], 360)
    cues = {"cmd5": R(o_mm - 0.9) - t0, "cmd6": R(o_r2 - 0.9) - t0, "cmd7": R(o_fb - 0.8) - t0, "cmd8": R(A(["rattle", "1.4"], 372) - 1.2) - t0,
            "hl1": R(o_flag1) - t0, "hl2": R(o_flag1 + 1.6) - t0, "hl3": R(o_flag2) - t0,
            "hl4": R(o_mm + 3.2) - t0, "hl5": R(o_r2 + 1.8) - t0, "hl6": R(o_fb + 3.2) - t0, "hl7": R(A(["rattle", "1.4"], 372) + 1.6) - t0}
    P[3].append(dict(kind="typer", name="s4a", t0=t0, t1=t_card1, session="s3", cues=cues, preroll=4, fade_in=0.4,
                     highlights=[r"1:(opt-level=3)|note|full optimization", r"2:(-O3)|good|full optimization", r"1:(overflow-checks=on)|note|overflow checks",
                                 r"5:real\s+(\S+ s)|note|rustc", r"6:real\s+(\S+ s)|good|Rattle", r"7:real\s+(\S+ s)|note|rustc",
                                 r"8:real\s+(\S+ s)|good|Rattle"]))
    P[3].append(dict(kind="ken", name="s4b", t0=t_card1, t1=t_card2, src="card:runtime", keys=[(0, (0, 0, 1920, 1080)), (1, (40, 22, 1880, 1058))]))
    P[3].append(dict(kind="ken", name="s4c", t0=t_card2, t1=t1, src="card:quick", keys=[(0, (0, 0, 1920, 1080)), (1, (40, 22, 1880, 1058))], fade_out=0.4))

    # ---- 5: proofs
    t0, t1 = S[4], S[5]
    t_read = R(A(["readme", "from", "github"], 630))
    cues = {"cmd2": R(A(["pretty", "simple"], 540) - 0.6) - t0, "cmd3": R(A(["in", "rust"], 550) + 1.2) - t0,
            "cmd4": R(A(["add", "one", "line"], 565) - 0.2) - t0, "cmd5": R(A(["whole", "diff"], 570) + 0.4) - t0,
            "cmd6": R(A(["proof", "mode"], 582) + 0.8) - t0, "cmd7": R(A(["look", "at", "the", "caller"], 590) + 0.3) - t0,
            "cmd8": R(A(["without", "proofs"], 618) - 0.6) - t0, "cmd9": R(A(["no", "errors"], 622) - 1.0) - t0, "cmd10": R(A(["no", "errors"], 622) + 0.5) - t0, "cmd11": R(A(["no", "errors"], 622) + 2.0) - t0,
            "hl1": R(A(["exact", "fact"], 558) + 0.4) - t0, "hl2": R(A(["requires", "that"], 566) + 0.3) - t0 if False else R(A(["contract"], 566) + 1.5) - t0,
            "hl3": R(A(["about", "two", "seconds"], 574) + 0.8) - t0, "hl4": R(A(["refuses", "again"], 592) + 0.8) - t0}
    P[4].append(dict(kind="typer", name="s5a", t0=t0, t1=t_read, session="s4", cues=cues, preroll=1, fade_in=0.4,
                     highlights=[r"3:(2 < \(length [^)]*\))|bad|cannot prove", r"4:(requires \{[^}]*\})|good|the contract",
                                 r"5:real\s+(\S+ s)|good|verified", r"7:(goal third-requires)|bad|refused at the call"]))
    P[4].append(dict(kind="ken", name="s5b", t0=t_read, t1=t1, src="pic:unproved",
                     keys=[(0, (1130, 1035, 3130, 2160)), (1, (1180, 1100, 3080, 2160))], fade_out=0.4))

    # ---- 6: weird things
    t0, t1 = S[5], S[6]
    cues = {"cmd2": R(A(["22", "small"], 650) + 0.2) - t0, "cmd3": R(A(["overflow"], 679) - 1.4) - t0,
            "cmd4": R(A(["rattle", "always", "checks"], 683) - 0.4) - t0 if False else R(A(["always", "checks"], 683) - 1.6) - t0,
            "cmd5": R(A(["stack", "overflow"], 706) - 0.4) - t0, "cmd6": R(A(["rattle", "just", "dies"], 712) - 2.8) - t0 if False else R(A(["just", "dies"], 712) - 3.0) - t0,
            "cmd7": R(A(["terabyte"], 726) - 1.8) - t0, "cmd8": R(A(["three", "programs"], 736) - 0.2) - t0,
            "hl1": R(A(["12", "of", "them"], 662)) - t0, "hl2": R(A(["7", "crash"], 668)) - t0, "hl3": R(A(["3", "don't"], 671)) - t0 if False else R(A(["3", "don't"], 670)) - t0,
            "hl4": R(A(["illegal", "instruction"], 696) + 0.3) - t0, "hl5": R(A(["just", "dies"], 712) + 1.0) - t0, "hl6": R(A(["no", "message"], 730) + 0.5) - t0}
    P[5].append(dict(kind="typer", name="s6", t0=t0, t1=t1, session="s5", cues=cues, preroll=1, fade_in=0.4, fade_out=0.4,
                     highlights=[r"2:(12 identical)|good|same output", r"2:(7 differ)|note|crash differently", r"2:(3 do not compile)|bad|not supported yet",
                                 r"4:(exit 132)|bad|SIGILL", r"6:(exit 133)|bad|dies silently", r"7:(exit 133)|bad|no message"]))

    # ---- 7: verdict + disclosure
    t0, t1 = S[6], TOTAL
    t_rel = R(A(["last", "thing"], 815) - 0.2)
    t_disc = R(A(["so", "everything", "you"], 822) - 0.3)
    variants = [(0.0, "card:summary"), (R(A(["compile", "speed"], 775)) - t0, "card:s_hl_compile"), (R(A(["five", "times"], 780)) - t0, "card:s_hl_edit"),
                (R(A(["program", "speed"], 788)) - t0, "card:s_hl_prog"), (R(A(["proofs", "this", "is"], 791)) - t0, "card:s_hl_proofs"),
                (R(A(["research", "preview"], 808)) - t0, "card:s_hl_edge")]
    P[6].append(dict(kind="ken", name="s7a", t0=t0, t1=t_rel, src="cards", variants=variants, keys=[(0, (0, 0, 1920, 1080)), (1, (0, 0, 1920, 1080))], fade_in=0.4))
    P[6].append(dict(kind="ken", name="s7b", t0=t_rel, t1=t_disc, src="top", keys=[(0, (2580, 1105, 3180, 1443)), (1, (2610, 1160, 3150, 1464))] if False else
                     [(0, (2500, 1100, 3300, 1550)), (1, (2560, 1130, 3200, 1490))]))
    P[6].append(dict(kind="ken", name="s7c", t0=t_disc, t1=t1, src="card:disclosure", keys=[(0, (0, 0, 1920, 1080)), (1, (20, 11, 1900, 1069))], fade_out=0.8))
    return P


def pic_path(src, pics):
    if src == "top":
        return f"{GH}/top_c.png"
    if src == "goals":
        return pics
    if src.startswith("card:"):
        return f"{CARDS}/{src[5:]}.png"
    if src.startswith("pic:"):
        return pics[src[4:]]
    raise KeyError(src)


def print_plan(P):
    print(f"take {T:.0f} s -> {TOTAL:.1f} s ({TOTAL / 60:.2f} min), {len(sil)} silences, {len(GAPS)} cuts")
    for i, (a, b) in enumerate(zip(BND[:-1], BND[1:])):
        print(f"scene {i + 1} {SCENE_NAMES[i]:24s} {a:6.1f} - {b:6.1f}  ({b - a:5.1f} s)")
        for sh in P[i]:
            extra = ""
            if sh["kind"] == "typer":
                extra = "cues " + " ".join(f"{k}={v:.1f}" for k, v in sh["cues"].items())
            print(f"    {sh['name']:5s} {sh['kind']:6s} {sh['t0']:6.1f} - {sh['t1']:6.1f} ({sh['t1'] - sh['t0']:5.1f} s) {extra}")


# ------------------------------------------------------------------ rendering
def render_shot(sh, pics, force=False):
    out = f"{WORK}/{sh['name']}.mp4"
    dur = secs(sh["t0"], sh["t1"])
    if os.path.exists(out) and not force:
        return out, None
    if sh["kind"] == "typer":
        cues = dict(sh["cues"])
        cues["end"] = dur
        ov = [(f"{WORK}/{n}.png", a, b) for n, a, b in sh.get("overlays", [])]
        raw = vid.render_typer(f"{HOME}/typer/{sh['session']}", out, dur, cues, highlights=sh["highlights"], preroll=sh["preroll"],
                               overlays=ov, fade_in=sh.get("fade_in", 0.0), fade_out=sh.get("fade_out", 0.0),
                               cache=f"{WORK}/cache/{sh['session']}.json")
        return out, raw - dur
    src = sh["src"]
    if sh.get("variants"):
        vs = []
        for t, v in sh["variants"]:
            vs.append((t, pics[v] if v in pics else pic_path(v if v.startswith("card:") else "card:" + v, pics)))
        variants = vs
    else:
        variants = pic_path(src, pics)
    overlay = None
    if sh.get("fx"):
        import intro_fx
        overlay = intro_fx.make(sh["fx"], dur, sh["keys"])
    vid.kenburns(variants, sh["keys"], dur, out, fade_in=sh.get("fade_in", 0.0), fade_out=sh.get("fade_out", 0.0), overlay=overlay)
    return out, None


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    pics = prep_pictures()
    P = scene_plans()
    if cmd == "plan":
        print_plan(P)
        return
    if cmd == "render":
        force = "--force" in sys.argv
        only = [a for a in sys.argv[2:] if not a.startswith("--")]
        for i in range(7):
            for sh in P[i]:
                if only and sh["name"] not in only:
                    continue
                out, over = render_shot(sh, pics, force or bool(only))
                note = "" if over is None else f"  story length vs slot: {over:+.2f} s" + ("   <-- OVERRUN, will be cut" if over > 0.1 else "")
                print(f"rendered {sh['name']} ({secs(sh['t0'], sh['t1']):.1f} s){note}", flush=True)
        return
    if cmd == "assemble":
        assemble(P)
        return


def assemble(P):
    out_dir = f"{HOME}/final"
    os.makedirs(out_dir, exist_ok=True)
    clips = [f"{WORK}/{sh['name']}.mp4" for i in range(7) for sh in P[i]]
    for c in clips:
        if not os.path.exists(c):
            raise SystemExit(f"missing {c}: run render first")
    silent = f"{WORK}/video_silent.mp4"
    vid.concat(clips, silent)
    # ---- audio
    vid.write_wav(f"{WORK}/voice_raw.wav", y)
    m = vid.loudnorm(f"{WORK}/voice_raw.wav", f"{WORK}/voice_n.wav", I=-16.0)
    print("voice", m["input_i"], "LUFS -> -16")
    voice = vid.decode(f"{WORK}/voice_n.wav")
    amb_len = int(TOTAL) + 3
    if not os.path.exists(f"{WORK}/amb.wav"):
        vid.run(["/home/USER/rattle_video/.venv/bin/python", f"{HOME}/tools/ambient.py", f"{WORK}/amb_src.wav", str(amb_len), "--seed", "5"])
        a = vid.decode(f"{WORK}/amb_src.wav")
        vid.write_wav(f"{WORK}/amb_raw.wav", a)
        vid.loudnorm(f"{WORK}/amb_raw.wav", f"{WORK}/amb.wav", I=-36.0, TP=-9.0, LRA=20.0)
    amb = vid.decode(f"{WORK}/amb.wav")
    mix = np.zeros(int(round(TOTAL * SR)) + SR, np.float32)
    vid.place(mix, voice, 0.0)
    n = min(len(amb), len(mix))
    fade = np.ones(n, np.float32)
    k = int(2.0 * SR)
    fade[:k] = np.linspace(0, 1, k)
    fade[-k:] = np.linspace(1, 0, k)
    mix[:n] += amb[:n] * fade
    for i in range(7):
        for sh in P[i]:
            if sh["kind"] == "typer":
                c = vid.clip_audio(f"{WORK}/{sh['name']}.mp4")
                vid.place(mix, c, fr(sh["t0"]) / FPS, gain=1.0)
    mix = mix[:int(round(TOTAL * SR))]
    vid.write_wav(f"{WORK}/mix_raw.wav", mix)
    mm = vid.loudnorm(f"{WORK}/mix_raw.wav", f"{WORK}/mix_final.wav", I=-15.0, TP=-1.5)
    print("mix", mm["input_i"], "LUFS, TP", mm["input_tp"], "-> -15 / -1.5")
    final = f"{out_dir}/rattle-compiler-test.mp4"
    vid.run(vid.FFMPEG + ["-i", silent, "-i", f"{WORK}/mix_final.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                          "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-shortest", final])
    print("wrote", final)
    with open(f"{out_dir}/chapters.txt", "w") as f:
        for i in range(7):
            t = fr(BND[i]) / FPS
            f.write(f"{int(t // 60)}:{int(t % 60):02d} {SCENE_NAMES[i]}\n")
    print(open(f"{out_dir}/chapters.txt").read())


if __name__ == "__main__":
    main()
