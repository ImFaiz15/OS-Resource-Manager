#!/usr/bin/env bash
# Shows one example at a time so you can take your own Ubuntu screenshot.
# Save each screenshot in screenshots/ using the file name shown, then run:
#     python3 report/build_report.py
cd "$(dirname "$0")/.." || exit 1

step() {   # step <screenshot-name> <command>
    clear
    echo "\$ $2"
    bash -c "$2"
    echo
    read -r -p ">> Screenshot now, save as screenshots/$1.png, then press Enter "
}

bash scripts/make_test_files.sh /tmp/osrm_test > /dev/null

# steps.txt format: name|title|command   (everything after the 2nd '|' is the command)
while IFS='|' read -r -u 3 name title command; do
    step "$name" "$command"
done 3< scripts/steps.txt
echo "All steps shown. Now run: python3 report/build_report.py"
