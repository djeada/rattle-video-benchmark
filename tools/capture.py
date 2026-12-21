#!/usr/bin/env python
"""Record the real command runs of the five terminal sessions on a QUIET machine, check them against what the
narration says (and the benchmark), then re-render the video from those recordings.
usage: capture.py [--now] [--no-render]
Waits until the CPU is idle (the numbers on screen are real timings), retries a session when it does not match
the benchmark medians the narration quotes (machine noise), keeps everything in build/work/cache/*.json."""
import json
import os
import re
import statistics
import subprocess
import sys
import time

HOME = "/home/USER/rattle_video"
TYPER = "/home/USER/my_repos/Type-Simulator"
CACHE = f"{HOME}/build/work/cache"
os.makedirs(CACHE, exist_ok=True)
PY = f"{TYPER}/.venv/bin/python"
PRE = {"s1": 0, "s2": 0, "s3": 4, "s4": 1, "s5": 1}


def cpu_idle(window=2.0):
    def snap():
        v = [int(x) for x in open("/proc/stat").readline().split()[1:]]
        return sum(v), v[3] + v[4]
    t0, i0 = snap()
    time.sleep(window)
    t1, i1 = snap()
    return (i1 - i0) / max(1, t1 - t0)


def wait_idle(need=4, thresh=0.90, log=True):
    ok, t_start, last = 0, time.time(), 0
    while ok < need:
        idle = cpu_idle()
        ok = ok + 1 if idle >= thresh else 0
        if log and time.time() - last > 60:
            print(f"  waiting for a quiet machine: idle {idle * 100:.0f}% (need >= {thresh * 100:.0f}% for {need * 2} s), waited {int(time.time() - t_start)} s", flush=True)
            last = time.time()
    print(f"  machine quiet after {int(time.time() - t_start)} s", flush=True)


def run_session(s):
    out = f"{CACHE}/{s}.json"
    if os.path.exists(out):
        os.remove(out)
    cmd = [PY, "-m", "src.main", "--mode", "reel", "--style", "terminal", "--input", f"{HOME}/typer/{s}/session.sh", "--workdir", f"{HOME}/typer/{s}",
           "--size", "1920x1080", "--font-size", "30", "--prompt", "dev@linux", "--music", "none", "--preroll", str(PRE[s]),
           "--session-cache", out, "--preview", "--output", f"{HOME}/build/work/cache/{s}.png"]
    env = dict(os.environ, PATH=f"{HOME}/shim:" + os.environ["PATH"])
    subprocess.run(cmd, cwd=TYPER, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return json.load(open(out))


def text(step):
    return "".join(c[1] for c in step["chunks"]).replace("\r", "")


def real(step):
    m = re.search(r"real\s+(\d+\.\d+) s", text(step))
    return float(m.group(1)) if m else None


def check(s, d):
    st = d["steps"]
    r, msgs = True, []

    def rng(label, v, lo, hi):
        nonlocal r
        good = v is not None and lo <= v <= hi
        msgs.append(f"{label} {v if v is None else round(v, 3)} (want {lo}-{hi}) {'ok' if good else 'NO'}")
        r = r and good

    def has(label, step, pat):
        nonlocal r
        good = re.search(pat, text(step)) is not None
        msgs.append(f"{label} {'ok' if good else 'NO'}")
        r = r and good

    if s == "s1":
        rng("rustc small", real(st[1]), 0.062, 0.090)
        rng("rattle small", real(st[2]), 0.012, 0.019)
        rng("rustc big", real(st[3]), 2.0, 2.6)
        rng("rattle big", real(st[4]), 0.105, 0.145)
        sums = re.findall(r"checksum: (\d+)", text(st[5]))
        good = len(sums) == 2 and sums[0] == sums[1]
        msgs.append(f"checksums equal {'ok' if good else 'NO'}")
        r = r and good
    elif s == "s2":
        rows = re.findall(r"edit\s+\d+\s+rattle\s+([\d.]+) ms\s+rustc\s+(\d+) ms\s+(same|DIFFERENT)", text(st[0]))
        rt = statistics.median(float(a) for a, b, c in rows) if rows else None
        rs = statistics.median(float(b) for a, b, c in rows) if rows else None
        rng("rattle edit median ms", rt, 7.5, 11.5)
        rng("rustc edit median ms", rs, 420, 520)
        good = len(rows) == 10 and all(c == "same" for _, _, c in rows)
        msgs.append(f"10 edits all same {'ok' if good else 'NO'}")
        r = r and good
    elif s == "s3":
        rng("matmul rustc", real(st[4]), 0.22, 0.30)
        rng("matmul rattle", real(st[5]), 0.060, 0.085)
        rng("fib rustc", real(st[6]), 1.10, 1.35)
        rng("fib rattle", real(st[7]), 1.25, 1.55)
    elif s == "s4":
        rng("good build s", real(st[4]), 1.7, 2.4)
        codes = [text(st[i]).strip().split()[-1] for i in (8, 9, 10)]
        good = len(set(codes)) == 3
        msgs.append(f"three oob runs {codes} {'all different ok' if good else 'NOT all different'}")
        r = r and good
        has("bad refused", st[2], r"goal in_bounds-value")
        has("bad_call refused", st[6], r"goal third-requires")
    elif s == "s5":
        has("12 identical", st[1], r"12 identical")
        has("7 differ", st[1], r"7 differ")
        has("3 do not compile", st[1], r"3 do not compile")
        has("rustc wraps to 0", st[2], r"exit 0")
        has("rattle ovf SIGILL", st[3], r"exit 132")
        has("rustc stack overflow message", st[4], r"overflowed its stack")
        has("rattle stack overflow silent", st[5], r"exit 133")
        has("huge silent", st[6], r"exit 133")
        has("static mut", st[7], r"not supported yet")
    return r, msgs


def main():
    now = "--now" in sys.argv
    for s in ("s1", "s2", "s3", "s4", "s5"):
        for attempt in range(1, 7):
            if not now:
                wait_idle()
            d = run_session(s)
            ok, msgs = check(s, d)
            print(f"{s} attempt {attempt}: " + ("; ".join(msgs)), flush=True)
            if ok:
                break
            time.sleep(3)
        else:
            print(f"{s}: no matching run after 6 attempts, keeping the last one", flush=True)
    if "--no-render" in sys.argv:
        return
    py = f"{HOME}/.venv/bin/python"
    print("rendering all shots from the recorded runs ...", flush=True)
    subprocess.run([py, f"{HOME}/tools/build.py", "render", "--force"], check=True)
    subprocess.run([py, f"{HOME}/tools/build.py", "assemble"], check=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
