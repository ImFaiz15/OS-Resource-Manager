#!/usr/bin/env bash
# Runs all tests and keeps a copy of the output.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tests -t . -v 2>&1 | tee outputs/trace_tests.txt
