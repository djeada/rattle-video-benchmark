#!/bin/bash
# Copies upstream's first programs to _work/src/NAME.rs with the dialect line removed, so the SAME
# file is read by rustc and (as a .rs file, which is in the Rust dialect) by rattle.
set -euo pipefail
cd /home/USER/rattle_video
mkdir -p _work/src _work/expected
for d in demos/first_programs/*/; do
  n=$(basename "$d")
  [ -f "$d/src/main.rt" ] || continue
  sed '/^#!\[dialect(Rust)\]/d' "$d/src/main.rt" > "_work/src/$n.rs"
  cp "$d/expected.txt" "_work/expected/$n.txt"
done
ls _work/src | wc -l
