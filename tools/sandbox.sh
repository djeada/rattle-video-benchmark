#!/bin/bash
# Runs a command with the community-built Rattle binary and nothing else of ours visible.
#
#   tools/sandbox.sh [-w WORKDIR] -- COMMAND [ARGS...]
#
# - no network, own pid/ipc/uts namespaces (bwrap --unshare-all)
# - whole filesystem read-only, /home and /tmp replaced by empty tmpfs, so our files, keys and
#   tokens are not visible
# - only the Rattle install (read-only) and WORKDIR (read-write) are bound back in
# - memory capped by a transient systemd scope, swap off, so a runaway build kills itself
#   instead of freezing the desktop
set -euo pipefail

RATTLE_HOME=${RATTLE_HOME:-/home/USER/rattle_video/community/rattle-x86_64-linux}
MEM=${SANDBOX_MEM:-8G}
work=$PWD
tools=$(dirname "$(realpath "$0")")
if [ "${1:-}" = "-w" ]; then work=$(realpath "$2"); shift 2; fi
[ "${1:-}" = "--" ] && shift
[ $# -gt 0 ] || { echo "usage: sandbox.sh [-w WORKDIR] -- COMMAND..." >&2; exit 2; }

exec systemd-run --user --scope --collect --quiet -p MemoryMax="$MEM" -p MemorySwapMax=0 -- \
  bwrap \
    --unshare-all --die-with-parent --new-session \
    --ro-bind / / \
    --dev /dev --proc /proc \
    --tmpfs /home --tmpfs /tmp --tmpfs /root --tmpfs /run \
    --ro-bind "$RATTLE_HOME" "$RATTLE_HOME" \
    --ro-bind "$tools" "$tools" --ro-bind "$(dirname "$tools")/shim" "$(dirname "$tools")/shim" \
    --bind "$work" "$work" \
    --chdir "$work" \
    --setenv HOME /tmp --setenv RATTLE_SANDBOX 1 --setenv PATH "$(dirname "$tools")/shim:$RATTLE_HOME/bin:/usr/local/bin:/usr/bin:/bin" \
    --setenv RATTLE_HOME "$RATTLE_HOME" \
    "$@"
