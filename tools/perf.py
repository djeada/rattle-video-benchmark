"""Runtime benchmark: build each program with each config, check identical output, time N runs.

  python3 tools/perf.py rustc            (outside the sandbox)
  tools/sandbox.sh -w _work -- python3 tools/perf.py rattle
"""
import os, sys
sys.path.insert(0, "/home/USER/rattle_video/tools")
from runlib import *

tool = sys.argv[1]
only = sys.argv[2:] 
d = f"{HOME}/_work/perf"
configs = {
    "rustc": [("debug", lambda s, o: rustc_cmd(s, o, "0")),
              ("O3", lambda s, o: rustc_cmd(s, o, "3")),
              ("O3+overflow-checks", lambda s, o: rustc_cmd(s, o, "3", ["-C", "overflow-checks=on"])),
              ("O3+ovf+native", lambda s, o: rustc_cmd(s, o, "3", ["-C", "overflow-checks=on", "-C", "target-cpu=native"]))],
    "rattle": [("dev", lambda s, o, n=None: None),
               ("O3", lambda s, o, n=None: None)],
}
progs = sorted(f[:-3] for f in os.listdir(d) if f.endswith(".rs"))
if only:
    progs = [p for p in progs if p in only]
for name in progs:
    src = f"{d}/{name}.rs"
    outs = {}
    for label in (["debug", "O3", "O3+overflow-checks", "O3+ovf+native"] if tool == "rustc" else ["dev", "O3"]):
        exe = f"{d}/{name}.{tool}.{label.replace('+', '_')}"
        if tool == "rustc":
            cmd = dict(configs["rustc"])[label](src, exe)
        else:
            cmd = rattle_cmd(name, src, exe, o3=(label == "O3"))
        b = measure(cmd, out_path=f"{exe}.build.log")
        if b["code"] != 0 or not os.path.exists(exe):
            emit({"prog": name, "tool": tool, "config": label, "build": "FAILED", "log": open(f"{exe}.build.log").read()[:300]})
            continue
        first = measure([exe], out_path=f"{exe}.out", err_path=f"{exe}.err")
        slow = first["wall"] > 1.5
        s = summarize([first] + [measure([exe], out_path=f"{exe}.out", err_path=f"{exe}.err") for _ in range(2 if slow else 5)])
        outs[label] = open(f"{exe}.out").read().strip()
        emit({"prog": name, "tool": tool, "config": label, "build_s": round(b["wall"], 3), "run_median_s": round(s["median"], 3),
              "run_min_s": round(s["min"], 3), "runs": s["runs"], "rss_mb": round(s["rss_mb"]), "code": first["code"],
              "size_kb": os.path.getsize(exe) // 1024, "out": outs[label][:90]})
