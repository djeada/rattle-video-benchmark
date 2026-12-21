"""Proved builds (rattle-run --proved) and their refusals, timed. Runs inside the sandbox."""
import os, sys
sys.path.insert(0, "/home/USER/rattle_video/tools")
from runlib import *
d = f"{HOME}/_work/proofs"
RR = f"{RH}/bin/rattle-run"
cases = [("hello.rt", "verified"), ("word_frequency.rs", "verified"), ("prime_explorer.rs", "verified"),
         ("good", "verified"), ("bad", "refused"), ("bad_call", "refused")]
for case, expect in cases:
    cmd = [RR, "--proved", "--build-only", case]
    log = f"{d}/{case}.proved.log"
    s = repeat(cmd, runs=5, warmup=1, cwd=d, out_path=log, err_path=log + ".err")
    emit({"case": case, "expect": expect, "median_s": round(s["median"], 3), "min_s": round(s["min"], 3),
          "max_s": round(s["max"], 3), "codes": s["codes"], "rss_mb": round(s["rss_mb"])})
