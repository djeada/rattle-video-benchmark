wc -l wf.rs big.rs
time rustc -o wf-rs wf.rs
time rattle-build -o wf-rt wf.rs
time rustc -o big-rs big.rs
time rattle-build -o big-rt big.rs
./big-rs; ./big-rt
ls -lh wf-rs wf-rt big-rs big-rt
