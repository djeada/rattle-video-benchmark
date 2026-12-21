#!/bin/bash
# Builds and runs every program in cases/ with rustc and with Rattle and sorts them into three groups.
same=(); crash=(); nobuild=()
for f in cases/*.rs; do
  n=$(basename $f .rs)
  rustc --edition 2024 -o /tmp/$n.rs.bin $f 2>/dev/null
  if ! rattle-build -o /tmp/$n.rt.bin $f >/dev/null 2>&1; then nobuild+=($n); continue; fi
  (cd /tmp && ./$n.rs.bin >$n.rs.out 2>$n.rs.err; echo $? >$n.rs.code; ./$n.rt.bin >$n.rt.out 2>$n.rt.err; echo $? >$n.rt.code) 2>/dev/null
  if cmp -s /tmp/$n.rs.out /tmp/$n.rt.out && cmp -s /tmp/$n.rs.code /tmp/$n.rt.code && cmp -s /tmp/$n.rs.err /tmp/$n.rt.err; then same+=($n); else crash+=($n); fi
done
echo "$(( ${#same[@]} + ${#crash[@]} + ${#nobuild[@]} )) programs"
echo "${#same[@]} identical: output, exit code and stderr"
echo "${#crash[@]} differ: ${crash[*]}"
echo "${#nobuild[@]} do not compile with Rattle: ${nobuild[*]}"
