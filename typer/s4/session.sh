tar xf crates.tar
cat bad/src/main.rt
rattle-run --proved bad 2>&1 | grep -E '^error|^ +goal'
diff bad/src/main.rt good/src/main.rt
time rattle-run --proved --build-only -o good-bin good >/dev/null
./good-bin; echo $?
rattle-run --proved bad_call 2>&1 | grep -E '^error|^ +goal'
rattle-run --build-only -o oob-bin oob >/dev/null 2>&1
./oob-bin; echo $?
./oob-bin; echo $?
./oob-bin; echo $?
