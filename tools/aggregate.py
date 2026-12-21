"""Turns results/*.jsonl into results/summary.json and prints the numbers the script quotes."""
import json
import statistics as st
import sys

R = "/home/USER/rattle_video/_work/results"


def load(name):
    return [json.loads(l) for l in open(f"{R}/{name}") if l.startswith("{")]


S = {}

# ---- compile time -------------------------------------------------------------------------
rows = load("compile-rustc.jsonl") + load("compile-rattle.jsonl")
c = {}
for r in rows:
    c.setdefault((r["group"], r["prog"]), {})[(r["tool"], r["config"])] = r
fp = {k[1]: v for k, v in c.items() if k[0] == "first_programs"}
ratios_dev = [v[("rustc", "dev")]["median_s"] / v[("rattle", "dev")]["median_s"] for v in fp.values()]
ratios_o3 = [v[("rustc", "O3")]["median_s"] / v[("rattle", "O3")]["median_s"] for v in fp.values()]
S["first_programs"] = {
    "count": len(fp),
    "rustc_dev_ms_median": st.median(v[("rustc", "dev")]["median_s"] for v in fp.values()) * 1000,
    "rattle_dev_ms_median": st.median(v[("rattle", "dev")]["median_s"] for v in fp.values()) * 1000,
    "ratio_dev_median": st.median(ratios_dev), "ratio_dev_min": min(ratios_dev), "ratio_dev_max": max(ratios_dev),
    "rustc_O3_ms_median": st.median(v[("rustc", "O3")]["median_s"] for v in fp.values()) * 1000,
    "rattle_O3_ms_median": st.median(v[("rattle", "O3")]["median_s"] for v in fp.values()) * 1000,
    "ratio_O3_median": st.median(ratios_o3),
    "size_kb_rustc_median": st.median(v[("rustc", "dev")]["size_kb"] for v in fp.values()),
    "size_kb_rattle_median": st.median(v[("rattle", "dev")]["size_kb"] for v in fp.values()),
    "word_frequency": {t: fp["word_frequency"][(t, "dev")]["median_s"] * 1000 for t in ("rustc", "rattle")},
}
gen = {}
for k, v in c.items():
    if k[0] != "generated":
        continue
    d = {"lines": v[("rustc", "dev")]["lines"], "rustc_dev_s": v[("rustc", "dev")]["median_s"],
         "rattle_dev_s": v[("rattle", "dev")]["median_s"],
         "rustc_cpu_s": v[("rustc", "dev")]["cpu_s"], "rattle_cpu_s": v[("rattle", "dev")]["cpu_s"],
         "rustc_rss_mb": v[("rustc", "dev")]["rss_mb"], "rattle_rss_mb": v[("rattle", "dev")]["rss_mb"],
         "size_kb_rustc": v[("rustc", "dev")]["size_kb"], "size_kb_rattle": v[("rattle", "dev")]["size_kb"]}
    d["ratio"] = d["rustc_dev_s"] / d["rattle_dev_s"]
    if ("rustc", "O3") in v and ("rattle", "O3") in v:
        d["rustc_O3_s"] = v[("rustc", "O3")]["median_s"]; d["rattle_O3_s"] = v[("rattle", "O3")]["median_s"]
    gen[k[1]] = d
S["generated"] = gen

# ---- incremental --------------------------------------------------------------------------
inc = {}
for r in load("incremental.jsonl"):
    if "edit_to_binary_ms" in r:
        inc.setdefault(r["n"], {})[r["tool"]] = r
S["incremental"] = {n: {t: {"median_ms": v["edit_to_binary_ms"]["median"], "max_ms": v["edit_to_binary_ms"]["max"],
                            "to_output_ms": v["edit_to_output_ms"]["median"], "distinct_outputs": v["distinct_outputs"], "edits": v["edits"]}
                        for t, v in d.items()} for n, d in inc.items()}

# ---- runtime ------------------------------------------------------------------------------
perf = {}
for r in load("perf-rustc.jsonl") + load("perf-rattle.jsonl"):
    if "run_median_s" not in r:
        print("FAILED", r)
        continue
    perf.setdefault(r["prog"], {})[f"{r['tool']}/{r['config']}"] = r
P = {}
for p, d in sorted(perf.items()):
    outs = {v["out"] for v in d.values()}
    P[p] = {k: v["run_median_s"] for k, v in d.items()}
    P[p]["identical_output"] = len(outs) == 1
    a, b = d["rustc/O3+overflow-checks"]["run_median_s"], d["rattle/O3"]["run_median_s"]
    P[p]["rattle_vs_rustc_O3ovf"] = a / b     # >1: Rattle faster
S["perf"] = P

# ---- proofs -------------------------------------------------------------------------------
S["proofs"] = {r["case"]: {"median_s": r["median_s"], "codes": r["codes"], "expect": r["expect"]} for r in load("proofs.jsonl")}

# ---- edge cases ---------------------------------------------------------------------------
E = {t: {r["case"]: r for r in load(f"edge-{t}.jsonl") if r["case"] != "ovf2"} for t in ("rustc", "rattle")}
groups = {"identical": [], "crash_differs": [], "no_build": []}
for case, a in sorted(E["rustc"].items()):
    b = E["rattle"][case]
    if b.get("build_code") != 0:
        groups["no_build"].append(case)
    elif a["stdout"] == b["stdout"] and a["run_code"] == b["run_code"] and a["stderr"] == b["stderr"]:
        groups["identical"].append(case)
    else:
        groups["crash_differs"].append(case)
S["edge"] = groups

json.dump(S, open(f"{R}/summary.json", "w"), indent=1, default=str)

# ---- print --------------------------------------------------------------------------------
f = S["first_programs"]
print(f"[compile, {f['count']} programs] rustc {f['rustc_dev_ms_median']:.0f} ms vs rattle {f['rattle_dev_ms_median']:.0f} ms median; ratio median {f['ratio_dev_median']:.1f}x (min {f['ratio_dev_min']:.1f}x, max {f['ratio_dev_max']:.1f}x)")
print(f"   word_frequency: rustc {f['word_frequency']['rustc']:.0f} ms, rattle {f['word_frequency']['rattle']:.0f} ms")
print(f"   O3: rustc {f['rustc_O3_ms_median']:.0f} ms vs rattle {f['rattle_O3_ms_median']:.0f} ms (ratio {f['ratio_O3_median']:.1f}x); binary KB median rustc {f['size_kb_rustc_median']:.0f} vs rattle {f['size_kb_rattle_median']:.0f}")
for n, d in gen.items():
    print(f"[{n}: {d['lines']} lines] rustc {d['rustc_dev_s']:.3f} s (cpu {d['rustc_cpu_s']:.2f}, {d['rustc_rss_mb']} MB) vs rattle {d['rattle_dev_s']:.3f} s (cpu {d['rattle_cpu_s']:.2f}, {d['rattle_rss_mb']} MB) -> {d['ratio']:.1f}x; binary {d['size_kb_rustc']} vs {d['size_kb_rattle']} KB")
for n, d in S["incremental"].items():
    print(f"[incremental n={n}] " + ", ".join(f"{t}: median {v['median_ms']} ms (max {v['max_ms']}), to-output {v['to_output_ms']} ms, {v['distinct_outputs']}/{v['edits']} distinct" for t, v in d.items()))
print("[runtime] prog: rustc-debug rustc-O3 rustc-O3+ovf rustc-native | rattle-dev rattle-O3 | rattle faster by (vs O3+ovf) | identical")
for p, d in P.items():
    print(f"  {p:8} {d['rustc/debug']:6.3f} {d['rustc/O3']:6.3f} {d['rustc/O3+overflow-checks']:6.3f} {d.get('rustc/O3+ovf+native', float('nan')):6.3f} | {d['rattle/dev']:6.3f} {d['rattle/O3']:6.3f} | {d['rattle_vs_rustc_O3ovf']:.2f}x | {d['identical_output']}")
print("[proofs]", {k: v["median_s"] for k, v in S["proofs"].items()})
print("[edge]", {k: len(v) for k, v in groups.items()}, groups)
