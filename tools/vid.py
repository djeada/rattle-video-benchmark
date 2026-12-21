"""Assembly helpers for the Rattle video. Use with the typer venv python (numpy, Pillow)."""
import json
import os
import re
import subprocess
import wave

import numpy as np
from PIL import Image

SR, FPS, W, H = 48000, 30, 1920, 1080
HOME = "/home/USER/rattle_video"
TYPER_REPO = "/home/USER/my_repos/Type-Simulator"
TYPER_PY = f"{TYPER_REPO}/.venv/bin/python"
FFMPEG = ["ffmpeg", "-v", "error", "-y"]


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


# ------------------------------------------------------------------------------ audio basics
def decode(path, sr=SR):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], check=True, capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy()


def write_wav(path, x, sr=SR):
    x = np.clip(x, -1.0, 1.0)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def find_silences(x, sr=SR, thresh_db=-38.0, min_len=0.4, frame=0.01):
    n = int(frame * sr)
    k = len(x) // n
    rms = np.sqrt(np.mean(x[: k * n].reshape(k, n) ** 2, axis=1) + 1e-12)
    quiet = 20 * np.log10(rms) < thresh_db
    out, start = [], None
    for i, q in enumerate(quiet):
        if q and start is None:
            start = i
        if (not q or i == k - 1) and start is not None:
            end = i + (1 if q and i == k - 1 else 0)
            if (end - start) * frame >= min_len:
                out.append((start * frame, end * frame))
            start = None
    return out


class Tightened:
    """Narration with long pauses shortened. remap() maps original times to the new timeline."""

    def __init__(self, x, sr, max_gap=0.7, scene_min=1.5, scene_keep=1.0, thresh_db=-38.0, lead=0.3, tail=0.8):
        self.sr = sr
        sil = find_silences(x, sr, thresh_db, min_len=max_gap + 0.05)
        pieces, self.map, self.boundaries = [], [], []
        pos, t_new = 0, 0.0
        if sil and sil[0][0] < 0.01:                       # leading silence: keep only `lead`
            s, e = sil.pop(0)
            pos = int(max(0.0, e - lead) * sr)
        for s, e in sil:
            L = e - s
            if e >= len(x) / sr - 0.01:                    # trailing silence handled below
                continue
            keep = scene_keep if L >= scene_min else max_gap
            a, b, k = int(s * sr), int(e * sr), int(keep * sr)
            end_piece = a + k // 2
            piece = x[pos:end_piece]
            self.map.append((pos / sr, end_piece / sr, t_new))
            pieces.append(piece)
            t_new += len(piece) / sr
            if L >= scene_min:
                self.boundaries.append(t_new)              # centre of the kept pause
            pos = b - (k - k // 2)
        last = x[pos:]
        last_sil = find_silences(last, sr, thresh_db, min_len=0.3)
        if last_sil and last_sil[-1][1] >= len(last) / sr - 0.02:
            cut = int(min(last_sil[-1][0] + tail, len(last) / sr) * sr)
            last = last[:cut]
        self.map.append((pos / sr, pos / sr + len(last) / sr, t_new))
        pieces.append(last)
        self.x = np.concatenate(pieces)
        self.duration = len(self.x) / sr
        self.scenes = []
        edges = [0.0] + self.boundaries + [self.duration]
        for a, b in zip(edges[:-1], edges[1:]):
            self.scenes.append((a, b))

    def remap(self, t_old):
        best = None
        for o0, o1, n0 in self.map:
            if o0 <= t_old <= o1:
                return n0 + (t_old - o0)
            d = min(abs(t_old - o0), abs(t_old - o1))
            if best is None or d < best[0]:
                best = (d, n0 + (0 if t_old < o0 else o1 - o0))
        return best[1]


def loudnorm(in_path, out_path, I=-16.0, TP=-1.5, LRA=11.0):
    """Two-pass EBU R128 loudnorm."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", in_path, "-af", f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr, re.S).group(0))
    af = (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(FFMPEG + ["-i", in_path, "-af", af, "-ar", str(SR), out_path])
    return m


# ------------------------------------------------------------------------------ video shots
def enc_args():
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]


def frames(seconds):
    return max(1, round(seconds * FPS))


def kenburns(variants, keyframes, seconds, out, fade_in=0.0, fade_out=0.0, xfade=0.3, overlay=None):
    """variants: path, or [(start_s, path), ...] picture states that cross-fade at their start time.
    keyframes: [(fraction 0..1, (x0, y0, x1, y1)), ...] in source pixels (smooth zoom/pan, same for every variant)."""
    if isinstance(variants, str):
        variants = [(0.0, variants)]
    imgs = [(t, Image.open(pth).convert("RGB")) for t, pth in variants]
    n = frames(seconds)
    ff = fade_filter(seconds, fade_in, fade_out)
    vf = ["-vf", ff] if ff else []
    proc = subprocess.Popen(FFMPEG + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + vf + enc_args() + [out],
                            stdin=subprocess.PIPE)
    for i in range(n):
        t = i / max(1, n - 1)
        box = keyframes[-1][1]
        for (ta, ba), (tb, bb) in zip(keyframes[:-1], keyframes[1:]):
            if ta <= t <= tb:
                u = 0.0 if tb == ta else (t - ta) / (tb - ta)
                u = u * u * (3 - 2 * u)                                    # smoothstep
                box = tuple(a + (b - a) * u for a, b in zip(ba, bb))
                break
        sec = i / FPS
        k = max(j for j, (ts, _) in enumerate(imgs) if ts <= sec + 1e-9) if any(ts <= sec + 1e-9 for ts, _ in imgs) else 0
        frame = imgs[k][1].resize((W, H), Image.LANCZOS, box=box)
        if k > 0 and sec - imgs[k][0] < xfade:
            prev = imgs[k - 1][1].resize((W, H), Image.LANCZOS, box=box)
            frame = Image.blend(prev, frame, (sec - imgs[k][0]) / xfade)
        if overlay is not None:
            frame = overlay(frame, sec)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()


def still(png, seconds, out, fade=0.35):
    kenburns(png, [(0, (0, 0, W, H)), (1, (0, 0, W, H))], seconds, out, fade_in=fade, fade_out=fade)


def fade_filter(seconds, fade_in=0.0, fade_out=0.0):
    f = []
    if fade_in:
        f.append(f"fade=t=in:st=0:d={fade_in}")
    if fade_out:
        f.append(f"fade=t=out:st={max(0.0, seconds - fade_out):.3f}:d={fade_out}")
    return ",".join(f)


def render_typer(session_dir, out, seconds, cues, highlights=(), preroll=0, seed=7, prompt="dev@linux", title=None, extra=(),
                 overlays=(), fade_in=0.0, fade_out=0.0, cache=None):
    """cues: dict like {'cmd2': 3.1, 'hl1': 7.5, 'end': 14}; times are relative to the clip start.
    overlays: [(png, t0, t1)] full-frame RGBA pictures shown between t0 and t1. Returns the raw story length (s)."""
    cue = ",".join(f"{k}={v:.2f}" for k, v in cues.items())
    cmd = [TYPER_PY, "-m", "src.main", "--mode", "reel", "--style", "terminal", "--input", f"{session_dir}/session.sh",
           "--workdir", session_dir, "--size", f"{W}x{H}", "--font-size", "30", "--prompt", prompt, "--music", "none",
           "--key-volume", "0.45", "--seed", str(seed), "--cues", cue, "--output", out]
    if preroll:
        cmd += ["--preroll", str(preroll)]
    if title:
        cmd += ["--title", title]
    if cache:
        cmd += ["--session-cache", cache]
    for h in highlights:
        cmd += ["--highlight", h]
    cmd += list(extra)
    env = dict(os.environ, PATH=f"{HOME}/shim:" + os.environ["PATH"])
    run(cmd, cwd=TYPER_REPO, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                               capture_output=True, text=True).stdout.strip())
    # force the exact length so shots tile the narration
    tmp = out + ".fit.mp4"
    chain = f"tpad=stop_mode=clone:stop_duration=30,trim=duration={seconds:.3f},setpts=PTS-STARTPTS,fps={FPS}"
    inputs = ["-i", out]
    fc = f"[0:v]{chain}[v0]"
    last = "v0"
    for i, (png, t0, t1) in enumerate(overlays):
        inputs += ["-loop", "1", "-framerate", str(FPS), "-i", png]
        fc += f";[{last}][{i + 1}:v]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})':shortest=0[o{i}]"
        last = f"o{i}"
    ff = fade_filter(seconds, fade_in, fade_out)
    if ff:
        fc += f";[{last}]{ff}[vf]"
        last = "vf"
    run(FFMPEG + inputs + ["-filter_complex", fc, "-map", f"[{last}]", "-map", "0:a?", "-t", f"{seconds:.3f}",
                           "-af", f"apad=pad_dur=30,atrim=duration={seconds:.3f}", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), tmp])
    os.replace(tmp, out)
    return raw


def concat(clips, out):
    lst = out + ".txt"
    open(lst, "w").write("".join(f"file '{c}'\n" for c in clips))
    run(FFMPEG + ["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])


def clip_audio(path, sr=SR):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"], capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy() if p.returncode == 0 and p.stdout else np.zeros(0, np.float32)


def place(mix, clip, start_s, gain=1.0, sr=SR):
    a = int(start_s * sr)
    n = min(len(clip), len(mix) - a)
    if n > 0:
        mix[a:a + n] += clip[:n] * gain
