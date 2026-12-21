"""Differential run of each _work/edge/*.rs: rustc (debug) vs rattle (dev). Usage: edge.py rustc|rattle names..."""
import os, sys
sys.path.insert(0, "/home/USER/rattle_video/tools")
from runlib import *
tool = sys.argv[1]
d = f"{HOME}/_work/edge"
names = sys.argv[2:] or sorted(f[:-3] for f in os.listdir(d) if f.endswith(".rs"))
for n in names:
    src = f"{d}/{n}.rs"; exe = f"{d}/{n}.{tool}"
    if os.path.exists(exe): os.remove(exe)
    cmd = rustc_cmd(src, exe) if tool == "rustc" else rattle_cmd(n, src, exe)
    b = measure(cmd, out_path=f"{exe}.build.log")
    blog = open(f"{exe}.build.log").read()
    rec = {"case": n, "tool": tool, "build_code": b["code"], "build_ms": round(b["wall"] * 1000)}
    if b["code"] != 0 or not os.path.exists(exe):
        rec["build_msg"] = [l for l in blog.splitlines() if l.strip()][:4]
    else:
        r = measure([exe], cwd=d, out_path=f"{exe}.out", err_path=f"{exe}.err")
        rec.update({"run_code": r["code"], "stdout": open(f"{exe}.out").read(), "stderr": open(f"{exe}.err").read()[:400]})
    emit(rec)
