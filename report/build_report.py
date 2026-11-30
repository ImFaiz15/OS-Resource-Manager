#!/usr/bin/env python3
"""Build report/OS_Capstone_Report.docx.

For every example, screenshots/<name>.png (your own Ubuntu screenshot) is used
if it exists; otherwise the rendered output in report/assets/ is used.
Run `bash scripts/run_demo.sh` first so that outputs/ is up to date.
"""
import csv
import sys
import unittest
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
ASSETS, SHOTS, OUT = ROOT / "report" / "assets", ROOT / "screenshots", ROOT / "outputs"
TARGET = ROOT / "report" / "OS_Capstone_Report.docx"
AUTHOR = "mohdfaiz027"
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
figure_count = 0

doc = Document()


def setup():
    zoom = doc.settings.element.find(qn("w:zoom"))
    if zoom is not None:
        zoom.set(qn("w:percent"), "100")      # required by the Word schema
    page = doc.sections[0]
    page.page_width, page.page_height = Inches(8.27), Inches(11.69)   # A4
    page.left_margin = page.right_margin = Inches(0.85)
    page.top_margin = page.bottom_margin = Inches(0.8)
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size = "Calibri", Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    for level, size in ((1, 16), (2, 13)):
        style = doc.styles[f"Heading {level}"]
        style.font.name, style.font.size, style.font.color.rgb = "Calibri", Pt(size), NAVY
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    # page number in the footer
    footer = page.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    page.different_first_page_header_footer = True
    doc.core_properties.author = AUTHOR
    doc.core_properties.title = "Integrated OS Resource Manager - Capstone Report"


def heading(text, level=1):
    doc.add_heading(text, level)


def para(text):
    return doc.add_paragraph(text)


def bullets(items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def code(text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name, run.font.size = "Consolas", Pt(9.5)
    shade = OxmlElement("w:shd")
    shade.set(qn("w:val"), "clear")
    shade.set(qn("w:fill"), "EEF1F5")
    p._p.get_or_add_pPr().insert_element_before(
        shade, "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr")
    return p


def table(headers, rows, widths):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style, t.alignment = "Table Grid", WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for r, values in enumerate([headers] + rows):
        cells = t.rows[0].cells if r == 0 else t.add_row().cells
        for c, value in enumerate(values):
            cells[c].width = Inches(widths[c])
            cells[c].text = str(value)
            p = cells[c].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.runs[0].font.size = Pt(9.5)
            if r == 0:
                p.runs[0].bold = True
                shade = OxmlElement("w:shd")
                shade.set(qn("w:val"), "clear")
                shade.set(qn("w:fill"), "D6E0EC")
                cells[c]._tc.get_or_add_tcPr().append(shade)
    for i, col in enumerate(t.columns):
        t._tbl.tblGrid.gridCol_lst[i].w = Inches(widths[i])
    header = OxmlElement("w:tblHeader")
    t.rows[0]._tr.get_or_add_trPr().append(header)
    for row in t.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def csv_table(name, widths):
    with open(OUT / name, newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    table(rows[0], rows[1:], widths)


def picture(path, caption, max_width=6.4, max_height=8.0):
    global figure_count
    figure_count += 1
    w, h = Image.open(path).size
    width = min(max_width, max_height * w / h)
    doc.add_picture(str(path), width=Inches(width))
    last = doc.paragraphs[-1]
    last.alignment = WD_ALIGN_PARAGRAPH.CENTER
    last.paragraph_format.keep_with_next = True
    cap = doc.add_paragraph(style="Caption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.add_run(f"Figure {figure_count}. {caption}")


def example(name):
    """Command box followed by the screenshot (or rendered output)."""
    steps = {}
    for line in (ROOT / "scripts" / "steps.txt").read_text().splitlines():
        if line.strip():
            key, title, command = line.split("|", 2)
            steps[key] = (title, command)
    title, command = steps[name]
    para("Command:").paragraph_format.keep_with_next = True
    code(command).paragraph_format.keep_with_next = True
    own = SHOTS / f"{name}.png"
    if own.is_file():
        picture(own, f"{title} (Ubuntu terminal screenshot)")
    else:
        picture(ASSETS / f"{name}.png", f"{title} (rendered from actual program output)")


def architecture():
    """Draw the module diagram."""
    path = ASSETS / "architecture.png"
    img = Image.new("RGB", (1500, 820), "white")
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)

    def box(x, y, w, h, text, fill="#e8eef7"):
        d.rounded_rectangle([x, y, x + w, y + h], 14, fill=fill, outline="#1f3a5f", width=3)
        d.multiline_text((x + w / 2, y + h / 2), text, font=font, fill="#111111",
                         anchor="mm", align="center", spacing=8)

    def arrow(x1, y1, x2, y2):
        d.line([x1, y1, x2, y2], fill="#444444", width=3)
        d.polygon([(x2, y2), (x2 - 9, y2 - 15), (x2 + 9, y2 - 15)], fill="#444444")

    box(80, 20, 520, 90, "JSON input file\n(data/*.json)", "#fff4e0")
    box(900, 20, 520, 90, "User: menu or command line\n(main.py)", "#fff4e0")
    box(330, 190, 840, 100, "Controller (app.py)\nvalidation.py   logger.py")
    arrow(340, 110, 520, 188)
    arrow(1160, 110, 980, 188)
    names = ["scheduling.py\nCPU", "memory.py\nFit + paging",
             "deadlock.py\nBanker's", "storage.py\nDisk + files"]
    for i, name in enumerate(names):
        x = 40 + i * 365
        box(x, 390, 325, 120, name)
        arrow(750, 292, x + 162, 388)
        arrow(x + 162, 512, 750, 608)
    box(1135, 570, 325, 90, "file_report.sh\n(Bash, find)", "#eef7e8")
    arrow(1297, 512, 1297, 568)
    box(330, 610, 700, 80, "reporting.py: tables, CSV, charts")
    box(330, 730, 700, 70, "outputs/  and  logs/activity.log", "#fff4e0")
    arrow(680, 692, 680, 728)
    img.save(path)
    return path


def run_tests():
    """Run the real test suite and return {test name: 'Pass'/'Fail'}."""
    status = {}

    class Recorder(unittest.TextTestResult):
        def addSuccess(self, test):
            super().addSuccess(test)
            status[test._testMethodName] = "Pass"

        def addFailure(self, test, err):
            super().addFailure(test, err)
            status[test._testMethodName] = "Fail"

        def addError(self, test, err):
            super().addError(test, err)
            status[test._testMethodName] = "Fail"

    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    with open(ROOT / "logs" / "report_tests.log", "w") as stream:
        result = unittest.TextTestRunner(stream=stream, resultclass=Recorder).run(suite)
    return status, result.testsRun, len(result.failures) + len(result.errors)


def build():
    setup()
    status, total, failed = run_tests()

    # ---------- cover ----------
    for _ in range(6):
        para("")
    for text, size, bold in (
            ("Operating Systems Capstone Project", 14, False),
            ("Integrated OS Resource Manager", 28, True),
            ("Scheduling, Memory, Deadlock, Storage and Reporting in Python and Bash", 13, False),
            ("", 40, False), ("Submitted by", 12, False), (AUTHOR, 18, True),
            ("November 2026", 12, False)):
        p = para("")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.font.size, run.bold = Pt(size), bold
        if bold:
            run.font.color.rgb = NAVY
    doc.add_page_break()

    heading("Contents")
    table(["Section", "Topic", "Marks"],
          [["Phase 1", "System design and planning", 20],
           ["Phase 2", "Core resource-management modules", 20],
           ["Phase 3", "Analysis and comparison", 20],
           ["Phase 4", "Testing and reliability", 20],
           ["Phase 5", "Documentation and demonstration", 20],
           ["Appendix", "Terminal screenshot and file list", "-"]], [1.1, 4.2, 0.8])
    heading("Summary", 2)
    para("This project is a single menu-driven application that simulates the main "
         "resource-management tasks of an operating system. It reads one JSON input file, "
         "runs 5 CPU scheduling, 3 memory allocation, 3 page replacement and 6 disk "
         "scheduling algorithms, applies the Banker's algorithm and deadlock detection, "
         "and produces tables, CSV files, charts and an activity log. A Bash script "
         f"supplies a live file report. The test suite ran {total} tests with {failed} failures.")

    # ---------- phase 1 ----------
    heading("Phase 1: System Design and Planning")
    heading("1.1 Problem statement", 2)
    para("Operating-system algorithms are usually studied one at a time in separate "
         "programs, which makes them hard to compare. The aim is one application that "
         "accepts common input, runs the algorithms through a shared interface, measures "
         "them with the same metrics and rejects bad input safely.")
    heading("1.2 Modules", 2)
    table(["Module", "File", "Responsibility"],
          [["Controller", "app.py", "Menu, command line, flow between modules"],
           ["Scheduling", "scheduling.py", "FCFS, SJF, SRTF, Priority, Round Robin"],
           ["Memory", "memory.py", "First/Best/Worst Fit; FIFO, LRU, Optimal"],
           ["Deadlock", "deadlock.py", "Safety check, resource request, detection"],
           ["Storage", "storage.py, file_report.sh", "Disk scheduling and file report"],
           ["Reporting", "reporting.py", "Text tables, CSV export, charts"],
           ["Reliability", "validation.py, logger.py", "Input checks and activity log"]],
          [1.2, 1.9, 3.2])
    picture(architecture(), "Modular architecture and data flow", max_width=4.8)
    heading("1.3 Workflow", 2)
    for step in ("The user picks a menu option or gives a command.",
                 "The controller loads the JSON file and logs the start of the run.",
                 "Each module validates its own section of the input.",
                 "Algorithms run and return plain Python data structures.",
                 "The reporting module prints tables and saves traces, CSV files and charts.",
                 "Success or failure is logged and an exit code is returned."):
        doc.add_paragraph(step, style="List Number")
    heading("1.4 Data design", 2)
    table(["Data", "Structure", "Fields or meaning"],
          [["Process", "frozen dataclass", "pid, arrival, burst, priority"],
           ["Gantt chart", "list of tuples", "(pid, start, end)"],
           ["Ready queue", "deque", "Round Robin order"],
           ["Memory blocks", "list of int", "Free KB in each block"],
           ["Page frames", "list and two dicts", "Frames, load time, last use"],
           ["Banker's state", "vector and matrices", "available, maximum, allocation, need"],
           ["Disk requests", "list of int", "Cylinder numbers; head path is a list"],
           ["File record", "dict", "path, modified, bytes"]], [1.4, 1.7, 3.2])
    heading("1.5 Implementation plan", 2)
    table(["Stage", "Work", "Result"],
          [["1", "Design modules and input format", "Architecture, sample JSON"],
           ["2", "Write core modules and menu", "Working application"],
           ["3", "Add datasets and comparisons", "Tables and charts"],
           ["4", "Add validation, logging and tests", "Test suite and log"],
           ["5", "Document and demonstrate", "README and this report"]], [0.7, 3.2, 2.4])

    # ---------- phase 2 ----------
    heading("Phase 2: Core Resource-Management Modules")
    para("Four resource modules are implemented, which exceeds the required three. "
         "All commands are run from the project folder. Each figure caption states whether "
         "it is a terminal screenshot or a rendering of actual program output.")
    heading("2.1 Setup and menu", 2)
    example("01_setup")
    example("02_menu")
    heading("2.2 CPU scheduling", 2)
    para("SJF and Priority are non-preemptive; SRTF is preemptive. A smaller priority "
         "number means higher priority. Ties go to the earlier arrival. In Round Robin, "
         "processes arriving during a time slice join the queue before the preempted one. "
         "Waiting = turnaround - burst; response = first start - arrival.")
    example("03_gantt")
    example("04_schedule")
    heading("2.3 Memory management", 2)
    para("Allocation uses variable partitioning, so the unused part of a block can serve "
         "a later request. External fragmentation here is the share of free memory "
         "outside the largest free block.")
    example("05_memory")
    heading("2.4 Deadlock management", 2)
    para("The Banker's algorithm finds a safe sequence and tests each resource request "
         "against the initial state. A separate detection routine reports deadlocked "
         "processes for a second state.")
    example("06_deadlock")
    heading("2.5 Storage and Bash integration", 2)
    para("Disk totals for C-SCAN and C-LOOK include the return jump. The file report "
         "calls the Bash script with a safe argument list (no shell string), and Python "
         "parses its output.")
    example("07_disk")
    code("find \"$dir\" -type f -printf '%p | %TY-%Tm-%Td %TH:%TM:%TS | %s\\n' | sort")
    example("08_files")

    # ---------- phase 3 ----------
    heading("Phase 3: Analysis and Comparison")
    table(["Dataset file", "Character"],
          [["sample_input.json", "5 processes, textbook memory and disk strings"],
           ["dataset_cpu_heavy.json", "Long bursts mixed with short ones; Belady page string"],
           ["dataset_light_load.json", "Short bursts with gaps between arrivals"]], [2.4, 3.9])
    example("09_compare")
    heading("3.1 CPU scheduling (sample dataset)", 2)
    csv_table("scheduling.csv", [1.3, 0.8, 0.8, 0.8, 0.7, 1.0, 0.9])
    picture(OUT / "chart_scheduling.png", "Waiting, turnaround and response time by algorithm")
    heading("Average waiting time across datasets", 2)
    csv_table("compare_cpu.csv", [1.5, 1.5, 1.5, 1.5])
    picture(OUT / "chart_compare_cpu.png", "Average waiting time on the three datasets")
    bullets([
        "SRTF gave the lowest average waiting time on all three datasets (6.60, 9.33, 0.43). "
        "It assumes burst times are known and can starve long processes.",
        "On the sample data, Round Robin had the highest waiting time (14.60) and the most "
        "context switches (10), but its response time (4.60) was close to SRTF (4.40) and far "
        "better than FCFS (11.40).",
        "On the CPU-heavy data FCFS was worst (22.67): the first long job delays the short "
        "ones behind it (convoy effect).",
        "Under light load FCFS, SJF and Priority tie (1.00) because the ready queue rarely "
        "offers a choice that changes the result.",
        "Context-switch time is treated as zero, which favours preemptive algorithms."])
    heading("3.2 Memory allocation and page replacement", 2)
    csv_table("allocation.csv", [1.5, 1.1, 0.9, 1.4, 1.4])
    csv_table("paging.csv", [1.6, 1.2, 1.2, 1.4])
    picture(OUT / "chart_paging.png", "Page faults against number of frames (sample dataset)")
    heading("Page faults across datasets", 2)
    csv_table("compare_paging.csv", [1.5, 1.5, 1.5, 1.5])
    bullets([
        "Best Fit placed all four sample requests; First Fit and Worst Fit each failed the "
        "426 KB request. This result depends on the dataset and is not a general rule.",
        "Optimal had the fewest faults everywhere. It needs future knowledge, so it is only "
        "a benchmark.",
        "LRU beat FIFO on the sample data (12 against 15) but lost on the CPU-heavy string "
        "(10 against 9), so neither always wins.",
        "On that string FIFO has 9 faults with 3 frames and 10 with 4 (Belady's anomaly); "
        "this is checked by a test."])
    heading("3.3 Disk scheduling", 2)
    csv_table("disk.csv", [2.0, 2.0, 1.6])
    picture(OUT / "chart_disk.png", "Total head movement (sample dataset)")
    heading("Head movement across datasets", 2)
    csv_table("compare_disk.csv", [1.5, 1.5, 1.5, 1.5])
    bullets([
        "SSTF had the lowest movement on all datasets (tied with LOOK on the CPU-heavy one), "
        "but distant requests can starve when new nearby requests keep arriving.",
        "FCFS was always worst because the head repeatedly crosses the disk.",
        "LOOK and C-LOOK never did worse than SCAN and C-SCAN because they stop at the last "
        "request instead of the disk edge.",
        "The circular variants move further here but give more uniform waiting in theory; "
        "waiting time per request was not measured."])

    # ---------- phase 4 ----------
    heading("Phase 4: Testing and Reliability")
    para("Tests use Python's unittest module. Expected values for the sample data are "
         "hand-checkable textbook results. Random tests check properties such as: no "
         "overlapping CPU slices, SRTF never has a higher average wait than the others, "
         "Optimal never faults more than FIFO or LRU, and every disk request is served.")
    cases = [
        ("TC01", "Valid", "FCFS on sample data", "Avg wait 11.40", "test_fcfs"),
        ("TC02", "Valid", "SRTF on sample data", "Avg wait 6.60", "test_srtf"),
        ("TC03", "Valid", "Round Robin, q=3", "Avg wait 14.60", "test_round_robin"),
        ("TC04", "Valid", "FIFO, LRU, Optimal", "15, 12, 9 faults", "test_page_faults"),
        ("TC05", "Valid", "Banker's safety", "P1 P3 P4 P0 P2", "test_safe_sequence"),
        ("TC06", "Valid", "Deadlock detection", "P1 to P4", "test_deadlock_detected"),
        ("TC07", "Valid", "Six disk algorithms", "Textbook totals", "test_textbook_totals"),
        ("TC08", "Invalid", "Burst = -1", "Rejected", "test_negative_burst"),
        ("TC09", "Invalid", "Duplicate PID", "Rejected", "test_duplicate_pid"),
        ("TC10", "Invalid", "Text as arrival time", "Rejected", "test_text_instead_of_number"),
        ("TC11", "Invalid", "Allocation > maximum", "Rejected", "test_allocation_over_maximum"),
        ("TC12", "Invalid", "Head outside disk", "Rejected", "test_head_outside_disk"),
        ("TC13", "Invalid", "Missing directory", "Rejected", "test_missing_directory"),
        ("TC14", "Boundary", "Quantum = 0", "Rejected", "test_zero_quantum"),
        ("TC15", "Boundary", "Single process", "Zero waiting", "test_single_process"),
        ("TC16", "Boundary", "One page frame", "3 faults", "test_one_frame"),
        ("TC17", "Boundary", "Exact memory fit", "No failure", "test_exact_fit"),
        ("TC18", "Boundary", "No disk requests", "Zero movement", "test_no_disk_requests"),
        ("TC19", "Boundary", "Empty directory", "Empty report", "test_empty_directory"),
        ("TC20", "System", "Run all modules", "Output files made",
         "test_run_all_writes_outputs"),
        ("TC21", "System", "Five bad JSON files", "Exit code 2",
         "test_bad_files_return_clean_errors")]
    table(["ID", "Type", "Input", "Expected", "Result"],
          [[a, b, c, d, status.get(e, "Not run")] for a, b, c, d, e in cases],
          [0.6, 0.9, 2.0, 1.8, 0.8])
    para(f"Full suite: {total} tests, {total - failed} passed, {failed} failed.")
    example("11_tests")
    heading("4.1 Exception handling", 2)
    table(["Exit code", "Meaning"],
          [[0, "Success"], [1, "Unexpected error, traceback written to the log"],
           [2, "Invalid input (also used by argparse for bad commands)"],
           [3, "System error such as a file permission problem"]], [1.2, 5.1])
    para("Limits: at most 1000 items per list, values up to 1,000,000 and total CPU burst "
         "up to 100,000. Booleans are not accepted as numbers.")
    example("10_invalid")
    heading("4.2 Activity logging", 2)
    para("Every run records time, level, command and result in logs/activity.log.")
    example("12_log")

    # ---------- phase 5 ----------
    heading("Phase 5: Documentation and Demonstration")
    heading("5.1 Execution steps (Ubuntu)", 2)
    code("sudo apt update\n"
         "sudo apt install -y python3 python3-matplotlib unzip\n"
         "unzip os_resource_manager.zip\n"
         "cd os_resource_manager\n"
         "python3 main.py                 # interactive menu\n"
         "bash scripts/run_demo.sh        # run everything\n"
         "bash scripts/run_tests.sh       # run the tests")
    heading("5.2 Demonstration order", 2)
    table(["No.", "Command", "Point to explain"],
          [[1, "python3 main.py", "One integrated menu"],
           [2, "python3 main.py schedule", "Gantt charts and metrics"],
           [3, "python3 main.py memory", "Fit strategies and page faults"],
           [4, "python3 main.py deadlock", "Safe sequence and denied requests"],
           [5, "python3 main.py disk", "Head paths and totals"],
           [6, "python3 main.py files", "Python calling Bash"],
           [7, "python3 main.py compare", "Results across datasets"],
           [8, "python3 main.py all -i data/invalid/zero_frames.json", "Safe failure"]],
          [0.5, 3.4, 2.4])
    heading("5.3 Limitations and future work", 2)
    bullets(["The program simulates the algorithms; it does not control the real kernel.",
             "Times are integers, and context-switch and rotational delays are ignored.",
             "Possible additions: multilevel queues, process synchronisation and a graphical "
             "interface."])
    heading("5.4 Conclusion", 2)
    para("The application meets the five phases with one shared input format, interface, "
         "validation layer and log. The comparisons show that the best algorithm depends on "
         "the workload and the measure chosen.")
    heading("5.5 Reference", 2)
    para("A. Silberschatz, P. B. Galvin and G. Gagne, Operating System Concepts, Wiley.")

    # ---------- appendix ----------
    heading("Appendix A: Terminal screenshot")
    para("Screenshot from the mohdfaiz027@MFAWindow terminal. It lists files with their "
         "modification times using find, the same technique used in scripts/file_report.sh "
         "(the project script also records file size and sorts the lines).")
    picture(ASSETS / "student_file_report.png", "File report created with find and shown with cat",
            max_width=4.9)
    heading("Appendix B: Submitted files")
    table(["Path", "Contents"],
          [["README.md, main.py, osrm/", "Instructions and source code"],
           ["scripts/", "Bash scripts and the list of demonstration steps"],
           ["data/", "Sample, comparison and invalid input files"],
           ["tests/", "Test cases"],
           ["outputs/", "Output traces, CSV tables and charts"],
           ["logs/", "Activity log"],
           ["screenshots/", "Place for your own terminal screenshots"],
           ["report/", "This report and its build programs"]], [1.8, 4.5])

    doc.save(TARGET)
    print(f"Report written to {TARGET}  (tests: {total}, failed: {failed})")


if __name__ == "__main__":
    build()
