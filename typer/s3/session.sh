rustc -C opt-level=3 -C overflow-checks=on -o matmul-rs matmul.rs
rattle-build -O3 -o matmul-rt matmul.rs
rustc -C opt-level=3 -C overflow-checks=on -o fib-rs fib.rs
rattle-build -O3 -o fib-rt fib.rs
time ./matmul-rs
time ./matmul-rt
time ./fib-rs
time ./fib-rt
