#!/usr/bin/env bash
# Creates a few harmless text files for the file-report demonstration.
set -euo pipefail
target=${1:-/tmp/osrm_test}
mkdir -p "$target"
for i in 0 1 2 3 4; do
    echo "sample file $i" > "$target/file_$i.txt"
    sleep 1
done
echo "Created 5 files in $target"
