#!/bin/bash
# Final measurement pass. Run on an idle machine. Writes /home/USER/rattle_video/results/*.jsonl. rustc parts run outside the sandbox, rattle parts inside.
set -u
cd /home/USER/rattle_video
R=/home/USER/rattle_video/_work/results; mkdir -p $R
SB="tools/sandbox.sh -w /home/USER/rattle_video/_work --"
T=/home/USER/rattle_video/tools
{ echo "== before"; tools/machine_state.sh; } > $R/machine.txt
echo "[1/6] compile rustc";  python3 tools/compile_bench.py rustc  $R/compile-rustc.jsonl
echo "[2/6] compile rattle"; $SB python3 $T/compile_bench.py rattle $R/compile-rattle.jsonl
echo "[3/6] incremental";    for n in 100 300; do python3 tools/incr.py rustc $n 20; $SB python3 $T/incr.py rattle $n 20; done > $R/incremental.jsonl 2>/dev/null
echo "[4/6] runtime";        python3 tools/perf.py rustc > $R/perf-rustc.jsonl 2>/dev/null; $SB python3 $T/perf.py rattle > $R/perf-rattle.jsonl 2>/dev/null
echo "[5/6] proofs";         $SB python3 $T/proofs_bench.py > $R/proofs.jsonl 2>/dev/null
echo "[6/6] edge cases";     python3 tools/edge.py rustc > $R/edge-rustc.jsonl 2>/dev/null; $SB python3 $T/edge.py rattle > $R/edge-rattle.jsonl 2>/dev/null
{ echo "== after"; tools/machine_state.sh; } >> $R/machine.txt
echo done
