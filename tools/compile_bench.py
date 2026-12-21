"""Compile-time benchmark. rustc configs run outside the sandbox, rattle configs inside (via the rattle-build wrapper).

  python3 tools/compile_bench.py rustc  OUT.jsonl
  tools/sandbox.sh -w _work -- python3 tools/compile_bench.py rattle OUT.jsonl
"""
import os, sys
sys.path.insert(0, "/home/USER/rattle_video/tools")
from runlib import *

tool, outp = sys.argv[1], sys.argv[2]
RB = f"{HOME}/shim/rattle-build"
work = f"{HOME}/_work/cb-{tool}"
os.makedirs(work, exist_ok=True)

def cmds(src, exe):
    if tool == "rustc":
        return {"dev": rustc_cmd(src, exe, "0"), "O3": rustc_cmd(src, exe, "3")}
    return {"dev": [RB, src, "-o", exe], "O3": [RB, src, "-o", exe, "-O3"]}

jobs = []   # (group, name, src, runs)
for f in sorted(os.listdir(f"{HOME}/_work/src")):
    jobs.append(("first_programs", f[:-3], f"{HOME}/_work/src/{f}", 11))
for n in (30, 100, 300, 1000):
    if not os.path.exists(f"{HOME}/_work/big/big{n}.rs"):
        os.system(f"python3 {HOME}/tools/gen_big.py {n} {HOME}/_work/big/big{n}.rs")
    jobs.append(("generated", f"big{n}", f"{HOME}/_work/big/big{n}.rs", 7 if n <= 300 else 3))

with open(outp, "w") as fh:
    for group, name, src, runs in jobs:
        exe = f"{work}/{name}"
        for label, cmd in cmds(src, exe).items():
            if group == "generated" and label == "O3" and name == "big1000":
                continue
            s = repeat(cmd, runs=runs, warmup=1)
            lines = sum(1 for _ in open(src))
            rec = {"group": group, "prog": name, "lines": lines, "tool": tool, "config": label, "runs": s["runs"],
                   "median_s": round(s["median"], 4), "min_s": round(s["min"], 4), "max_s": round(s["max"], 4),
                   "cpu_s": round(s["cpu_median"], 4), "rss_mb": round(s["rss_mb"]), "codes": s["codes"],
                   "size_kb": os.path.getsize(exe) // 1024 if os.path.exists(exe) else None}
            fh.write(json.dumps(rec) + "\n"); fh.flush()
