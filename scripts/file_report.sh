#!/usr/bin/env bash
# Usage: file_report.sh <directory>
# Prints one line per file:  path | modification time | size in bytes
set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "usage: $0 <directory>" >&2
    exit 2
fi
if [[ ! -d "$1" ]]; then
    echo "directory not found: $1" >&2
    exit 3
fi
dir=$1
[[ $dir == -* ]] && dir="./$dir"     # do not let a name look like an option

find "$dir" -type f -printf '%p | %TY-%Tm-%Td %TH:%TM:%TS | %s\n' | sort
