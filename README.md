# Integrated OS Resource Manager

Operating Systems capstone project by **mohdfaiz027**.
One menu-driven Python application (with Bash integration) covering CPU
scheduling, memory management, deadlock handling, storage and reporting.

## Requirements
- Ubuntu (or another Linux with GNU `find`), Bash, Python 3.9 or newer
- Optional, for charts: `python3-matplotlib`
- Only for rebuilding the report: `python3-docx`, `python3-pil`, `fonts-dejavu-core`

```bash
sudo apt update
sudo apt install -y python3 python3-matplotlib python3-docx python3-pil fonts-dejavu-core unzip
unzip os_resource_manager.zip
cd os_resource_manager
```

## Run
| Command | Action |
|---|---|
| `python3 main.py` | Interactive menu |
| `python3 main.py schedule` | CPU scheduling |
| `python3 main.py memory` | Allocation and page replacement |
| `python3 main.py deadlock` | Banker's algorithm and detection |
| `python3 main.py disk` | Disk scheduling |
| `python3 main.py files -d /tmp/osrm_test` | File report through Bash |
| `python3 main.py compare` | Compare the three datasets |
| `python3 main.py all -i data/sample_input.json` | All simulation modules |
| `bash scripts/run_demo.sh` | Create test files and run everything |
| `bash scripts/run_tests.sh` | Run the test suite |

`all` runs scheduling, memory, deadlock and disk. Run `files` separately.
Use `-o FOLDER` to change the output folder.
Create test files before `files`: `bash scripts/make_test_files.sh /tmp/osrm_test`

## Sample input
`data/sample_input.json` has four sections:

| Section | Keys |
|---|---|
| `scheduling` | `quantum`, `processes` (`pid`, `arrival`, `burst`, `priority`) |
| `memory` | `blocks`, `requests`, `reference`, `frames` |
| `deadlock` | `available`, `maximum`, `allocation`, `requests_to_test`, `detection` |
| `storage` | `requests`, `head`, `disk_size`, `direction` (`up` or `down`) |

Bad examples for testing are in `data/invalid/`.

## Output
- `outputs/trace_<command>.txt`: output traces
- `outputs/*.csv`: comparison tables
- `outputs/chart_*.png`: charts
- `logs/activity.log`: activity log

Exit codes: 0 success, 1 unexpected error, 2 invalid input, 3 system error.

## Adding your own screenshots to the report
1. `bash scripts/capture_screenshots.sh` shows one example at a time.
2. Capture the terminal each time and save it in `screenshots/` with the name shown
   (for example `04_schedule.png`). PNG format is required.
3. `bash scripts/run_demo.sh && python3 report/build_report.py`

Any example without your screenshot keeps the rendered output image, labelled as
such. Open the new report and check the page layout.

## Project layout
```
main.py          entry point
osrm/            application modules
scripts/         Bash scripts
data/            input datasets
tests/           unit and integration tests
screenshots/     your terminal screenshots
report/          report and report builder
outputs/, logs/  generated files
```
