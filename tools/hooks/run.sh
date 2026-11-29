#!/bin/sh
# Shared by the hooks beside this file: run a tools/ script with whatever Python this computer has. No Python at all
# REFUSES rather than lets it through: a check that quietly does nothing when it cannot run is what this exists to stop.
top=$(git rev-parse --show-toplevel) || exit 1
script="$top/tools/$1"; shift
for py in "py -3" python3 python; do
  if $py -c "import sys" >/dev/null 2>&1; then
    out=$($py "$script" "$@" 2>&1); status=$?
    if [ $status -ne 0 ]; then
      echo "$out" | grep -v '^PASS' >&2
      echo "" >&2
      echo "Stopped by tools/hooks. Nothing has left this computer." >&2
    fi
    exit $status
  fi
done
echo "The checks could not run: no Python found (tried py -3, python3, python). Stopped. See tools/hooks/README.md." >&2
exit 1
