#!/usr/bin/env bash
# Runs the whole project once and saves all traces, CSV files and charts.
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/make_test_files.sh /tmp/osrm_test
for cmd in schedule memory deadlock disk compare files all; do
    python3 main.py "$cmd" > /dev/null
    echo "done: $cmd  ->  outputs/trace_$cmd.txt"
done
echo "Demo finished."
