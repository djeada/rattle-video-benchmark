"""Correctness sweep: build each first program with one toolchain, run it, compare to expected.txt.

  python3 tools/sweep.py rustc     (outside the sandbox)
  tools/sandbox.sh -w _work -- python3 tools/sweep.py rattle   (inside)
"""
import os
import sys
sys.path.insert(0, "/home/USER/rattle_video/tools")
from runlib import *

tool = sys.argv[1]
src_dir = f"{HOME}/_work/src"
out_dir = f"{HOME}/_work/sweep-{tool}"
os.makedirs(out_dir, exist_ok=True)

for f in sorted(os.listdir(src_dir)):
    name = f[:-3]
    src = f"{src_dir}/{f}"
    exe = f"{out_dir}/{name}"
    if tool == "rustc":
        cmd = rustc_cmd(src, exe)
    elif tool == "rattle":
        cmd = rattle_cmd(name, src, exe)
    else:
        sys.exit("tool?")
    b = measure(cmd, out_path=f"{out_dir}/{name}.build.log")
    if b["code"] != 0 or not os.path.exists(exe):
        emit({"prog": name, "tool": tool, "build": "FAILED", "code": b["code"]})
        continue
    r = measure([exe], out_path=f"{out_dir}/{name}.out", err_path=f"{out_dir}/{name}.err")
    want = open(f"{HOME}/_work/expected/{name}.txt", "rb").read()
    got = open(f"{out_dir}/{name}.out", "rb").read()
    emit({
        "prog": name, "tool": tool, "build_s": round(b["wall"], 4), "run_code": r["code"],
        "match": got == want, "size": os.path.getsize(exe),
    })
