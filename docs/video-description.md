# Title ideas
- I tested Anthropic's new compiler, Rattle, against Rust: speed, proofs and weird crashes
- Anthropic's Rattle vs rustc: 18x faster compile, but what about the programs?
- Rattle: a Rust-like language with proofs. I benchmarked it against rustc

# Description

Anthropic put a new programming language on GitHub: Rattle. It looks like Rust, but a function can carry a proof that the compiler checks. I ran it against Rust's compiler on my machine: compile speed, edit-to-binary time, speed of the compiled programs, the proof mode, and a set of edge cases.

IMPORTANT: Anthropic publishes no Rattle binary (the GitHub page has no releases), and building it from source takes 4 to 6 hours and 32 GiB of memory. Everything in this video was measured with an UNOFFICIAL community build (github.com/mikamika06/rattleup, built from upstream commit 3237c14 according to its BUILD-INFO). I did not build it myself, I ran it inside a sandbox (no network, read-only system, memory capped), and all numbers belong to that binary.

Chapters
0:00 Intro: what Rattle claims
0:55 Compile speed
2:29 Incremental builds
3:15 Speed of the compiled programs
5:00 The proofs
6:11 Weird things and edge cases
7:31 Verdict, and about the binary

What I measured (one machine, Intel i7-12700KF, rustc 1.96.0, Rattle community build of commit 3237c14)
- Compile, 26 sample programs from Rattle's own repo, same source file into both compilers: median 70 ms (rustc) vs 14 ms (Rattle), 4.7x; range 4.1x to 5.5x.
- Generated Rust program with 16,509 lines (300 modules, made by a script): 2.28 s vs 0.125 s, 18x. At 55,009 lines: 7.9 s vs 0.24 s, 33x.
- Edit to new binary, incremental mode: 463 ms (rustc) vs 9 ms (Rattle). Every binary's output was checked against rustc's.
- Optimized builds (rustc -O3 with overflow checks on, Rattle -O3), 8 small programs: Rattle faster on 3 (matrix multiply 3.5x, hash map 2.5x, word count 1.7x), about even on 2, rustc faster on 3 (6% to 12%). I cannot fully explain the wins.
- Compile time of the optimized build: 127 ms (rustc) vs 104 ms (Rattle), median of the 26 programs.
- Proof mode: an unproven `v[2]` is refused at compile time with the exact unproven goal; with a `requires` contract it builds in about 2 s; a caller that pushes only two elements is refused at the call. Without proofs (`--unproved`) the same read returned a different number on each run.
- Edge cases, 22 small programs: 12 identical output, 7 end differently (overflow, stack overflow, huge allocation, divide by zero, ...), 3 do not compile (static mut, union, std::process).

Method: same source file into both compilers (Rattle's `.rs` Rust dialect, one dialect line removed for rustc), rustc --edition 2024 with default flags unless noted, repeated runs on an idle machine, medians reported. Terminal clips are real runs of real commands. Single on-screen runs vary a few percent from the medians.

Links
- Rattle: https://github.com/anthropics/rattle
- Community build used here: https://github.com/mikamika06/rattleup
