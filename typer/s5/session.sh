tar xf cases.tar
./diff-all.sh
rustc -O -o ovf-rs ovf.rs; ./ovf-rs; echo "exit $?"
rattle-build -O3 -o ovf-rt ovf.rs 2>/dev/null; ./ovf-rt; echo "exit $?"
rustc -o so-rs stackoverflow.rs; ./so-rs; echo "exit $?"
rattle-build -o so-rt stackoverflow.rs 2>/dev/null; ./so-rt; echo "exit $?"
rattle-build -o huge-rt cases/bighuge.rs 2>/dev/null; ./huge-rt; echo "exit $?"
rattle-build -o sm staticmut.rs
