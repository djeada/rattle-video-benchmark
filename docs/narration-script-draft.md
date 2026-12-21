# Rattle video: script to reword (v2, FINAL NUMBERS, about 1,030 words = 7 to 8 minutes)

**How to use it:** reword every paragraph in your own voice and record it in one take. Leave a clear pause of about 2 seconds
between scenes (that is how I find the scene boundaries), and a short pause after each number. I cut the pauses and time the typing
on screen to your words. Change the phrasing freely. Keep the *meaning* of every number. If you say a different number, tell me and I check it.

**All numbers are measured** on an idle machine (i7-12700KF, rustc 1.96, Rattle upstream commit 3237c14, community build), median of
7 to 11 runs, same source file into both compilers. The "cheat sheet" at the bottom has the exact values. What you see on screen is a real run
and can differ by a millisecond or so from the median, so say "about" and never "exactly".

---

## Scene 1: The hook (GitHub page, about 45 s)

*On screen:* github.com/anthropics/rattle, slow zoom into the README lines about fast compilation.

> Anthropic just put a new programming language on GitHub. It's called Rattle.
> It looks like Rust, but a function can carry a mathematical proof, and the compiler checks that proof all the way down to the machine code.
> The README makes three promises about speed: debug builds ten times faster than Rust, under a hundred milliseconds from an edit to a new binary, and optimized code that competes with LLVM.
> It's a research preview, and it says clearly that it's not for production. But I wanted to know if those promises are real.
> So I put it next to rustc on my machine, and I tried to break it.

## Scene 2: Compile speed (terminal, about 1 min 40 s)

*On screen (session 1):* `wc -l`, then `time rustc` and `time rattle-build` on the small file, then the same two on the big file,
then both big programs run (same checksum), then `ls -lh` of the four binaries, then a chart card of compile time against program size (it closes the scene). The `real` times are highlighted.
(`rattle-build` is a tiny script of mine that only fills in the long list of standard-library flags and then starts the real compiler.)

> First test, the simplest one. This is a sixty-six-line program from the samples in Rattle's own repository. I changed nothing. The same file goes into both compilers.
> rustc: about seventy-five milliseconds. Rattle: about fifteen.
> Almost five times faster. I did this for all twenty-six sample programs, and the ratio stayed between four and five and a half.
> Now a real size. I generated a program with sixteen and a half thousand lines. rustc needs two point three seconds. Rattle needs about an eighth of a second. That's eighteen times, and both programs print the same checksum.
> Look at the files too. Four megabytes from rustc, under two hundred kilobytes from Rattle, for the small program. And for the big one, fifteen megabytes against two and a half.
> And the gap grows with size. At fifty-five thousand lines, rustc takes almost eight seconds. Rattle takes a quarter of a second. Thirty-three times.

## Scene 3: Incremental builds (terminal, about 40 s)

*On screen (session 2):* `python3 edit-loop.py`. Ten lines scroll by: for each edit the Rattle time, the rustc time, and "same output".

> The README says less than a hundred milliseconds from edit to binary. So I wrote a small loop. It changes one number in that big file, asks Rattle to rebuild, and then does the same with rustc's incremental mode, and compares what the two programs print.
> Rattle: around nine milliseconds. rustc: around four hundred and sixty. About fifty times. And every one of the twenty edits I measured produced the right new answer.

## Scene 4: Speed of the programs themselves (terminal + chart, about 1 min 30 s)

*On screen (session 3):* `time ./matmul-rs` and `time ./matmul-rt`, then `time ./fib-rs` and `time ./fib-rt`; then a chart card with all eight programs.

> Fast to compile doesn't help if the program is slow. So I wrote eight programs: primes, fibonacci, sorting, a hash map, a matrix multiply, and so on. Each one at full optimization in both compilers. And I switched on overflow checks in rustc, because Rattle always has them on.
> Matrix multiply: rustc about a quarter of a second, Rattle about seventy milliseconds. Three and a half times faster.
> Fibonacci: rustc one point two seconds, Rattle one point four. Rattle loses this one.
> Over all eight: Rattle is clearly faster on three, about even on two, and rustc is faster on three, by six to twelve percent.
> I can't fully explain the wins. The matrix code does use AVX2, but telling rustc to use my exact CPU didn't close the gap. And the hash map uses the same SipHash as Rust's standard library. So treat those results as "interesting", not "proven".
> One more thing. The quick build is not only quick to compile. On seven of the eight programs it runs within a third of its own optimized build. rustc's debug build is between two and twenty times slower than its release build.
> But the speed advantage is for the quick build. Rattle's optimized build takes about a hundred milliseconds on these small programs. rustc takes about a hundred and thirty.

## Scene 5: The proofs (terminal, about 2 min)

*On screen (session 4):* `cat bad/src/main.rt` (a function reading `v[2]`), the build with `--proved` (error, filtered to the key lines),
`diff` of the two versions (the added `requires` line), the build of the good version (about 2 s) and its run (exit code 30),
the caller that pushes only two elements (refused), and finally the same function built without proofs, run three times.

> Now the thing that makes Rattle strange. This function reads the third element of a vector. In Rust that's a runtime check. In Rattle's proof mode, the compiler refuses to build it.
> Look at the message. It prints the exact fact it couldn't prove: two is less than the length of the vector.
> I add one line, a contract: this function requires that the vector has more than two elements. That's the whole diff. Now it builds, in about two seconds. The proof does the job of the bounds check, so there is no check at run time.
> Now the caller. If I push only two elements and call it, the compiler refuses again, at the call. The bug never gets to run.
> But here is the other side. The same function, built without proofs. The vector has one element, and I read the third. No error, no panic. It returns a different number on every run. That's memory it should never have touched. The README warns about this: without proofs, Rattle gives you no guarantees.

## Scene 6: Weird things (terminal, about 1 min 40 s)

*On screen (session 5):* the overflow program in release mode with rustc and with Rattle, the stack overflow pair,
`static mut` refused, and then a script that runs all twenty-two test programs through both compilers and sorts them into three groups.

> I wrote twenty-two small programs that poke at edge cases, and ran them through both compilers. Float printing, Unicode, number parsing, big integers, sorting, threads, files.
> Twelve of them just print things, and all twelve gave byte-for-byte identical output. Seven crash on purpose, and three don't compile.
> The differences are the interesting part. Overflow: rustc in release mode wraps around silently and prints zero. Rattle always checks, even in its optimized build, and stops.
> A panic looks different too. rustc prints a message and aborts. Rattle prints the file and line, and then dies with an illegal-instruction signal.
> And a stack overflow: rustc tells you what happened. Rattle's program just dies. Same for asking for a terabyte of memory. No message at all.
> Three programs don't compile. `static mut`, `union`, and starting another process. The compiler says "not supported yet". That's honest, and the docs list these gaps.

## Scene 7: Verdict and disclosure (about 55 s)

*On screen:* the summary chart card, then the GitHub page again.

> So, the verdict. Compile speed: the promise holds, and then some. Five times faster on small programs, eighteen on big ones, under ten milliseconds for an edit. Program speed: competitive, not magic. Proofs: this is the real feature, and it works on the small cases I tried. Nobody knows yet how it scales.
> Remember, it's a research preview. It has known holes, and the README says don't trust it with anything important.
> And one thing I have to say. Anthropic doesn't publish a binary. Building Rattle from source takes four to six hours and thirty-two gigabytes of memory. So everything you saw was an unofficial community build of the same commit, which I ran in a sandbox without network access. I didn't build it myself, so these numbers belong to that binary. The links are in the description.
> If you want to see me build it from source, tell me in the comments. Thanks for watching.

---

## Cheat sheet (exact medians; say "about")

| Thing | rustc | Rattle | Ratio |
|---|---|---|---|
| 67-line program (wf.rs), debug / quick build | 76 ms | 16 ms | 4.8x |
| 26 sample programs, median | 70 ms | 14 ms | 4.7x (range 4.1 to 5.5) |
| 26 sample programs, optimized build, median | 127 ms | 104 ms | 1.2x |
| generated 1,659 lines | 0.276 s | 0.036 s | 7.6x |
| generated 5,509 lines | 0.78 s | 0.059 s | 13x |
| generated 16,509 lines | 2.28 s | 0.125 s | 18x |
| generated 55,009 lines | 7.93 s | 0.242 s | 33x |
| memory while compiling the 55k-line file | 1,335 MB | 388 MB | |
| incremental edit to binary, 16.5k lines | 463 ms | 9.0 ms | 51x |
| incremental edit to binary, 5.5k lines | 188 ms | 6.1 ms | 31x |
| binary size, small program (median of 26) | 4,299 KB | 194 KB | 22x |
| binary size, 16.5k-line program | 14.8 MB | 2.4 MB | 6x |
| proofs: good function / hello / word counter | 2.0 s / 2.4 s / 2.9 s | | |
| proofs: a refusal comes back after | 0.8 s | | |

Runtime, optimized, rustc with overflow checks on (seconds): matmul 0.259 vs 0.074 (Rattle 3.5x faster) · hashmap 0.503 vs 0.204 (2.5x) ·
words 0.203 vs 0.117 (1.7x) · collatz 0.554 vs 0.529 (even) · sieve 0.341 vs 0.335 (even) · sortu 0.427 vs 0.453 (rustc 6% faster) ·
fib 1.229 vs 1.399 (rustc 12% faster) · mandelbrot 0.526 vs 0.597 (rustc 12% faster). All eight print identical output in every configuration.

Edge cases: 22 programs, 12 identical (output, exit code and error text), 7 differ in how they crash, 3 do not compile (`static mut`, `union`, `std::process::Command`).
