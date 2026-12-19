#!/bin/bash
# Free 1-thick ring around each board in records.txt (exhaustive, every entry port).
# One idle-priority thread.  Board args must not be path-converted by Git Bash.
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*"
cd "$(dirname "$0")"
while read -r name core; do
  core="${core%$'\r'}"
  printf "%s  free 1-ring: " "$name"
  ./ringfree_conc.exe 1 "$core" | grep DONE
done < records.txt
