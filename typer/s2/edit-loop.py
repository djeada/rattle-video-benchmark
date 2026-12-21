#!/usr/bin/env python3
"""Edits one number in big.rs ten times. After each edit it asks Rattle (incremental mode, one
long-running process) to rebuild, then rebuilds with rustc (incremental) for comparison, runs both
programs and prints the times and whether they print the same."""
import os, re, subprocess, sys, time

RH = "/home/USER/rattle_video/community/rattle-x86_64-linux"
LIBS = "core,os,access,heap,global,alloc,std"
L = f"{RH}/toolchain/root/bazel-out/k8-fastbuild/bin/library"
src, edits = "big.rs", 10
text0 = open(src).read()
a = text0.index("mod m150 {"); b = text0.index("mod m151 {")

def edit(i):
    body = text0[a:b].replace("% 97 - 40", f"% {97 + i} - 40")
    open(src, "w").write(text0[:a] + body + text0[b:])

def out(exe):
    return subprocess.run([exe], capture_output=True, text=True).stdout.split("\n")[-2]

rt = [f"{RH}/bin/rattle", "build", "--unproved", "--incremental", "--crate-name", "big", "--output", "big-rt",
      "--library-crates", LIBS] + [f"{l}={L}/{l}/{l}.rti" for l in LIBS.split(",")] + [f"big={src},core,access,alloc,os,std"]
rs = ["rustc", "--edition", "2024", "-C", "incremental=cache", "-o", "big-rs", src]

edit(0)
t = time.perf_counter()
p = subprocess.Popen(rt, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
p.stdout.readline(); t_rt = time.perf_counter() - t
t = time.perf_counter(); subprocess.run(rs, stderr=subprocess.DEVNULL); t_rs = time.perf_counter() - t
print(f"first build   rattle {t_rt*1000:6.0f} ms    rustc {t_rs*1000:6.0f} ms", flush=True)
for i in range(1, edits + 1):
    edit(i)
    t = time.perf_counter(); p.stdin.write("\n"); p.stdin.flush(); ok = p.stdout.readline().strip(); t_rt = time.perf_counter() - t
    t = time.perf_counter(); subprocess.run(rs, stderr=subprocess.DEVNULL); t_rs = time.perf_counter() - t
    a1, a2 = out("./big-rt"), out("./big-rs")
    print(f"edit {i:2d}      rattle {t_rt*1000:6.1f} ms    rustc {t_rs*1000:6.0f} ms    {'same' if a1 == a2 else 'DIFFERENT'} output ...{a1[-6:]}", flush=True)
p.stdin.close(); p.wait()
