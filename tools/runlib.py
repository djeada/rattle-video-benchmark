"""Helpers shared by the Rattle video experiments.

Everything that times a command goes through measure(), which uses wait4 so that user/sys CPU time
and peak memory belong to that one child process only (not to the Python timer around it).
"""
import json
import os
import statistics
import subprocess
import sys
import time

HOME = "/home/USER/rattle_video"
RH = os.environ.get("RATTLE_HOME", f"{HOME}/community/rattle-x86_64-linux")
LIB = "core,os,access,heap,global,alloc,std"
DEPS = "core,access,alloc,os,std"
LIBDIR = f"{RH}/toolchain/root/bazel-out/k8-fastbuild/bin/library"


def rattle_cmd(name, src, out, o3=False, extra=()):
    """The same command line that rattle-run builds for an unproved build."""
    cmd = [f"{RH}/bin/rattle", "build", "--unproved"]
    if o3:
        cmd.append("-O3")
    cmd += list(extra)
    cmd += ["--crate-name", name, "--output", out, "--library-crates", LIB]
    cmd += [f"{lib}={LIBDIR}/{lib}/{lib}.rti" for lib in LIB.split(",")]
    cmd.append(f"{name}={src},{DEPS}")
    return cmd


def rustc_cmd(src, out, opt="0", extra=()):
    return ["rustc", "--edition", "2024", "-C", f"opt-level={opt}", *extra, "-o", out, src]


def measure(cmd, cwd=None, stdin_path=None, out_path=None, err_path=None, env=None):
    """Run cmd once. Returns dict(wall, user, sys, rss_mb, code). stdout+stderr go to out_path."""
    sin = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
    sout = open(out_path, "wb") if out_path else subprocess.DEVNULL
    serr = open(err_path, "wb") if err_path else subprocess.STDOUT
    t0 = time.perf_counter()
    p = subprocess.Popen(cmd, cwd=cwd, stdin=sin, stdout=sout, stderr=serr, env=env)
    _, status, ru = os.wait4(p.pid, 0)
    wall = time.perf_counter() - t0
    p.returncode = 0  # reaped by wait4
    if stdin_path:
        sin.close()
    if out_path:
        sout.close()
    if err_path:
        serr.close()
    code = os.waitstatus_to_exitcode(status)
    return {"wall": wall, "user": ru.ru_utime, "sys": ru.ru_stime, "rss_mb": ru.ru_maxrss / 1024, "code": code}


def repeat(cmd, runs=7, warmup=1, **kw):
    for _ in range(warmup):
        measure(cmd, **kw)
    rs = [measure(cmd, **kw) for _ in range(runs)]
    return summarize(rs)


def summarize(rs):
    walls = sorted(r["wall"] for r in rs)
    return {
        "runs": len(rs),
        "median": statistics.median(walls),
        "min": walls[0],
        "max": walls[-1],
        "cpu_median": statistics.median(r["user"] + r["sys"] for r in rs),
        "rss_mb": max(r["rss_mb"] for r in rs),
        "codes": sorted({r["code"] for r in rs}),
        "all": walls,
    }


def emit(obj):
    print(json.dumps(obj), flush=True)


def log(*a):
    print(*a, file=sys.stderr, flush=True)
