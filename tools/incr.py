"""Edit-to-binary latency.

  python3 tools/incr.py rustc N EDITS      # rustc -C incremental, one rustc run per edit
  tools/sandbox.sh ... python3 tools/incr.py rattle N EDITS   # rattle build --incremental, one process

Each edit changes one constant inside module m{N//2} of _work/big/bigN.rs, so the output changes; the
new binary is run after the timing and its checksum is compared with a fresh full build's.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
sys.path.insert(0, "/home/USER/rattle_video/tools")
from runlib import *

tool, n, edits = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
work = f"{HOME}/_work/incr-{tool}-{n}"
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
name = f"prog{n}"
src = f"{work}/{name}.rs"
exe = f"{work}/{name}"
shutil.copy(f"{HOME}/_work/big/big{n}.rs", src)
text0 = open(src).read()
mid = n // 2


def edit(i):
    # change the constant in `% 97 - 40` of the middle module only
    marker = f"mod m{mid} {{"
    at = text0.index(marker)
    end = text0.index("mod m", at + 5) if f"mod m{mid + 1} {{" in text0 else len(text0)
    body = text0[at:end].replace("% 97 - 40", f"% {97 + i} - 40")
    open(src, "w").write(text0[:at] + body + text0[end:])


def run_exe():
    return subprocess.run([exe], capture_output=True, text=True).stdout.strip().split("\n")[-1]


times, runs_ms, outs = [], [], []
refp = f"{HOME}/_work/incr-ref-{n}.json"
if tool == "rustc":
    cmd = rustc_cmd(src, exe, extra=["-C", f"incremental={work}/cache"])
    t = measure(cmd)  # cold, fills the cache
    emit({"tool": tool, "n": n, "first_build_s": round(t["wall"], 3)})
    for i in range(1, edits + 1):
        edit(i)
        t0 = time.perf_counter()
        m = measure(cmd)
        out = run_exe()
        times.append(m["wall"])                      # edit -> binary
        runs_ms.append(time.perf_counter() - t0)     # edit -> binary -> new output printed
        outs.append(out)
    json.dump(outs, open(refp, "w"))
else:
    ref = json.load(open(refp))
    cmd = rattle_cmd(name, src, exe, extra=["--incremental"])
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    t0 = time.perf_counter()
    first = p.stdout.readline().strip()   # the build that it does on start
    emit({"tool": tool, "n": n, "first_build_s": round(time.perf_counter() - t0, 3), "first": first})
    for i in range(1, edits + 1):
        edit(i)
        t0 = time.perf_counter()
        p.stdin.write("\n"); p.stdin.flush()
        line = p.stdout.readline().strip()
        t1 = time.perf_counter()
        assert line == "ok", line
        out = run_exe()
        t2 = time.perf_counter()
        times.append(t1 - t0)                        # edit -> "ok"
        runs_ms.append(t2 - t0)                      # edit -> ok -> new output printed
        outs.append(out)
        assert out == ref[i - 1], (i, out, ref[i - 1])   # the binary really has the edit
    p.stdin.close(); p.wait()

med = lambda v: round(sorted(v)[len(v) // 2] * 1000, 1)
emit({
    "tool": tool, "n": n, "edits": edits,
    "edit_to_binary_ms": {"median": med(times), "min": round(min(times) * 1000, 1), "max": round(max(times) * 1000, 1)},
    "edit_to_output_ms": {"median": med(runs_ms)},
    "distinct_outputs": len(set(outs)),
})
