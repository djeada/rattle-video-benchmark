# Rattle vs rustc: the code behind the video

Scripts, session files and raw results used to benchmark Anthropic's [Rattle](https://github.com/anthropics/rattle)
(a Rust-like language with proofs, research preview) against `rustc`, and to build the video about it.

This repository contains **no Rattle code and no Rattle binary**, and it is not affiliated with Anthropic.

## About the binary (read this first)

Anthropic publishes no Rattle binary: the GitHub page has no releases, and building from source takes 4 to 6 hours and
32 GiB of memory (per the Rattle README). Everything here was measured with an **unofficial community build**,
<https://github.com/mikamika06/rattleup> (release `rattle-3237c1496`, built from upstream commit `3237c14` according to its
BUILD-INFO; the `bin/rattle` sha256 was `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`).
I could not verify how that binary was built. It was only ever run inside the sandbox in `tools/sandbox.sh`
(bubblewrap: no network, read-only system, `/home` hidden, 8 GB memory cap). **All numbers belong to that binary**
on one machine (Intel i7-12700KF, rustc 1.96.0, Linux 6.17). If you reproduce this, use your own build.

## Results (idle machine, medians)

| What | rustc | Rattle |
|---|---|---|
| Compile, 26 sample programs from Rattle's repo, same source into both | 70 ms | 14 ms (4.7x; range 4.1x to 5.5x) |
| Generated program, 16,509 lines (300 modules) | 2.28 s | 0.125 s (18x) |
| Generated program, 55,009 lines | 7.9 s | 0.24 s (33x) |
| Edit to new binary, incremental (20 edits, outputs checked) | 463 ms | 9 ms |
| Optimized build (-O3) compile time, 26 programs | 127 ms | 104 ms |
| Run time of 8 small programs at -O3 (rustc with overflow checks on) | faster on 3 | faster on 3, even on 2 |
| 22 edge-case programs | | 12 identical, 7 end differently, 3 do not compile |
| Proof mode | | unproven `v[2]` refused with the exact goal; with a contract it verifies in about 2 s |

Raw records are in `_work/results/` (`summary.json` is produced by `tools/aggregate.py`).
Fairness choices: the same `.rs` source goes into both compilers (Rattle's Rust dialect, one dialect line removed for
rustc); `rustc --edition 2024` with default flags unless noted; for optimized runs rustc gets
`-C opt-level=3 -C overflow-checks=on` because Rattle always checks overflow.

## Layout

| Path | What |
|---|---|
| `tools/sandbox.sh`, `shim/` | sandbox wrapper; `shim/bash` runs every on-screen command inside it; `shim/rattle-build` fills in the long standard-library flags |
| `tools/runlib.py`, `sweep.py`, `compile_bench.py`, `incr.py`, `perf.py`, `proofs_bench.py`, `edge.py`, `gen_big.py`, `final_bench.sh`, `aggregate.py` | the benchmark harness (results go to `_work/results/`) |
| `typer/s1..s5/` | the five terminal sessions shown in the video (`session.sh` plus the small programs they use) |
| `tools/cards.py`, `github_shots*.py`, `intro_fx.py` | chart cards, page screenshots, the penguin intro overlay |
| `tools/transcribe.py`, `vid.py`, `build.py`, `capture.py`, `check.py`, `ambient.py` | turn a recorded narration into the video (see below) |
| `docs/` | the draft narration script and the video description |

## Using it

The scripts assume a project folder at `/home/USER/rattle_video` (and a Type-Simulator checkout, see below). Replace the
placeholder with your home first:

```bash
grep -rIl "/home/USER" . | xargs sed -i "s#/home/USER#$HOME#g"
```

1. Put a Rattle build at `community/rattle-x86_64-linux/` (or set `RATTLE_HOME`), and the 26 sample programs from
   Rattle's `tests/first_programs` in `demos/first_programs/` (`tools/prep_sources.sh` prepares them).
2. Benchmarks: `tools/final_bench.sh` on an idle machine, then `tools/aggregate.py`.
3. Video: put the narration at `take/take8.mp3`, transcribe it with `tools/transcribe.py` (faster-whisper large-v3,
   word timestamps), then `tools/capture.py` (records the real command runs of the five sessions on a quiet machine
   and checks them against the numbers the narration quotes) and `tools/build.py plan|render|assemble`.
   Terminal clips are rendered by the `reel` terminal style of a local Type-Simulator checkout (`TYPER_REPO` in
   `tools/vid.py`); it is not part of this repository.

Python: Pillow and numpy (`build.py`, `vid.py`, `cards.py`); Playwright for the page screenshots.

## Notes

- Timing numbers on screen are real runs; the benchmark medians above are what the narration quotes. Single runs vary a
  few percent. A run made while another heavy job was using the CPU was discarded.
- The terminal sessions use programs I wrote (`typer/s3`, `typer/s5`, `cases.tar`, `crates.tar`); the 66-line sample and
  the other `first_programs` belong to the Rattle repository (Apache-2.0) and are not copied here.
- No license file is included yet.
