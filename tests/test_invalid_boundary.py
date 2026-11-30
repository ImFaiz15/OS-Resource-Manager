"""Invalid input, boundary values and end-to-end integration."""
import tempfile
import unittest
from pathlib import Path

from osrm import deadlock, memory, scheduling, storage
from osrm.app import DEFAULT_INPUT, execute
from osrm.logger import ROOT
from osrm.validation import ValidationError

BAD = ROOT / "data" / "invalid"


def one(**changes):
    row = {"pid": "P1", "arrival": 0, "burst": 5, "priority": 1}
    row.update(changes)
    return [row]


class InvalidInputTests(unittest.TestCase):
    def rejects(self, func, *args):
        with self.assertRaises(ValidationError):
            func(*args)

    def test_empty_process_list(self):
        self.rejects(scheduling.parse_processes, [])

    def test_negative_burst(self):
        self.rejects(scheduling.parse_processes, one(burst=-1))

    def test_zero_burst(self):
        self.rejects(scheduling.parse_processes, one(burst=0))

    def test_text_instead_of_number(self):
        self.rejects(scheduling.parse_processes, one(arrival="two"))

    def test_boolean_instead_of_number(self):
        self.rejects(scheduling.parse_processes, one(burst=True))

    def test_duplicate_pid(self):
        self.rejects(scheduling.parse_processes, one() + one())

    def test_total_burst_limit(self):
        self.rejects(scheduling.parse_processes, one(burst=100_001))

    def test_zero_quantum(self):
        self.rejects(scheduling.round_robin, scheduling.parse_processes(one()), 0)

    def test_zero_frames(self):
        self.rejects(memory.paging, [1, 2], 0, "LRU")

    def test_empty_reference_string(self):
        self.rejects(memory.paging, [], 3, "LRU")

    def test_negative_block(self):
        self.rejects(memory.allocate, [-100], [10], "First Fit")

    def test_allocation_over_maximum(self):
        self.rejects(deadlock.safety, [1], [[1]], [[2]])

    def test_matrix_shape_mismatch(self):
        self.rejects(deadlock.safety, [1, 1], [[1, 1]], [[0]])

    def test_unknown_process_request(self):
        self.rejects(deadlock.request, [1], [[1]], [[0]], 5, [1])

    def test_head_outside_disk(self):
        self.rejects(storage.disk_schedule, [10], 200, 200, "up", "FCFS")

    def test_bad_direction(self):
        self.rejects(storage.disk_schedule, [10], 0, 200, "left", "SCAN")

    def test_missing_directory(self):
        self.rejects(storage.file_report, "/no/such/folder")


class BoundaryTests(unittest.TestCase):
    def test_single_process(self):
        procs = scheduling.parse_processes(one())
        for res in scheduling.run_all(procs, 1).values():
            self.assertEqual(res["summary"]["avg_waiting"], 0)

    def test_idle_cpu_before_arrival(self):
        procs = scheduling.parse_processes(one(arrival=10))
        _, summary = scheduling.metrics(procs, scheduling.fcfs(procs))
        self.assertAlmostEqual(summary["cpu_util"], 100 * 5 / 15)

    def test_one_frame(self):
        self.assertEqual(memory.paging([1, 1, 2, 1], 1, "FIFO")["faults"], 3)

    def test_exact_fit(self):
        res = memory.allocate([100], [100], "Best Fit")
        self.assertEqual((res["failed"], res["ext_frag"]), (0, 0.0))

    def test_zero_available_resources(self):
        self.assertFalse(deadlock.safety([0], [[2]], [[1]])["safe"])

    def test_no_disk_requests(self):
        for algo in storage.ALGORITHMS:
            self.assertEqual(
                storage.disk_schedule([], 5, 10, "up", algo)["movement"], 0)

    def test_requests_at_disk_edges(self):
        res = storage.disk_schedule([0, 199], 0, 200, "up", "SCAN")
        self.assertEqual(res["movement"], 199)

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(storage.file_report(folder), [])


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_all_writes_outputs(self):
        code, text = execute("all", DEFAULT_INPUT, self.out)
        self.assertEqual(code, 0)
        self.assertIn("DEADLOCK MANAGEMENT", text)
        for name in ("trace_all.txt", "scheduling.csv", "paging.csv", "disk.csv"):
            self.assertTrue((self.out / name).is_file(), name)

    def test_compare_datasets(self):
        self.assertEqual(execute("compare", DEFAULT_INPUT, self.out)[0], 0)

    def test_bad_files_return_clean_errors(self):
        files = sorted(BAD.glob("*.json"))
        self.assertEqual(len(files), 5)
        for path in files:
            code, text = execute("all", path, self.out)
            self.assertEqual(code, 2, path.name)
            self.assertTrue(text.startswith("Input error:"), text)

    def test_missing_input_file(self):
        self.assertEqual(execute("all", self.out / "none.json", self.out)[0], 2)

    def test_file_report_with_spaces_in_name(self):
        (self.out / "my file.txt").write_text("abc", encoding="utf-8")
        rows = storage.file_report(self.out)
        self.assertEqual((len(rows), rows[0]["bytes"]), (1, 3))


if __name__ == "__main__":
    unittest.main()
