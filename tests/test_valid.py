"""Valid inputs, checked against hand-verifiable textbook results."""
import random
import unittest

from osrm import deadlock, memory, scheduling, storage
from osrm.app import DEFAULT_INPUT
from osrm.validation import load_json

DATA = load_json(DEFAULT_INPUT)


class SchedulingTests(unittest.TestCase):
    def setUp(self):
        self.procs = scheduling.parse_processes(DATA["scheduling"]["processes"])
        self.results = scheduling.run_all(self.procs, 3)

    def check_wait(self, name, expected):
        self.assertAlmostEqual(self.results[name]["summary"]["avg_waiting"], expected)

    def test_fcfs(self):
        self.check_wait("FCFS", 11.4)

    def test_sjf(self):
        self.check_wait("SJF", 8.2)

    def test_srtf(self):
        self.check_wait("SRTF", 6.6)

    def test_priority(self):
        self.check_wait("Priority", 10.6)

    def test_round_robin(self):
        self.check_wait("RR (q=3)", 14.6)

    def test_random_invariants(self):
        rng = random.Random(7)
        for _ in range(200):
            procs = [scheduling.Process(f"P{i}", rng.randint(0, 20), rng.randint(1, 9),
                                        rng.randint(0, 5)) for i in range(rng.randint(1, 7))]
            results = scheduling.run_all(procs, rng.randint(1, 5))
            best = results["SRTF"]["summary"]["avg_waiting"]
            for res in results.values():
                g = res["gantt"]
                self.assertTrue(all(a[2] <= b[1] for a, b in zip(g, g[1:])))
                self.assertEqual(sum(e - s for _, s, e in g), sum(p.burst for p in procs))
                self.assertTrue(all(r["waiting"] >= 0 for r in res["rows"]))
                # SRTF is optimal for average waiting time
                self.assertLessEqual(best, res["summary"]["avg_waiting"] + 1e-9)


class MemoryTests(unittest.TestCase):
    def test_fit_strategies(self):
        m = DATA["memory"]
        counts = {s: memory.allocate(m["blocks"], m["requests"], s)["allocated"]
                  for s in memory.FITS}
        self.assertEqual(counts, {"First Fit": 3, "Best Fit": 4, "Worst Fit": 3})

    def test_page_faults(self):
        ref = DATA["memory"]["reference"]
        faults = [memory.paging(ref, 3, p)["faults"] for p in ("FIFO", "LRU", "Optimal")]
        self.assertEqual(faults, [15, 12, 9])

    def test_belady_anomaly_fifo(self):
        ref = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
        self.assertEqual(memory.paging(ref, 3, "FIFO")["faults"], 9)
        self.assertEqual(memory.paging(ref, 4, "FIFO")["faults"], 10)

    def test_optimal_is_never_worse(self):
        rng = random.Random(11)
        for _ in range(200):
            ref = [rng.randint(0, 8) for _ in range(rng.randint(1, 30))]
            frames = rng.randint(1, 5)
            best = memory.paging(ref, frames, "Optimal")["faults"]
            self.assertLessEqual(best, memory.paging(ref, frames, "FIFO")["faults"])
            self.assertLessEqual(best, memory.paging(ref, frames, "LRU")["faults"])


class DeadlockTests(unittest.TestCase):
    def setUp(self):
        d = DATA["deadlock"]
        self.state = (d["available"], d["maximum"], d["allocation"])
        self.det = d["detection"]

    def test_safe_sequence(self):
        res = deadlock.safety(*self.state)
        self.assertTrue(res["safe"])
        self.assertEqual(res["sequence"], [1, 3, 4, 0, 2])

    def test_request_granted_and_denied(self):
        self.assertTrue(deadlock.request(*self.state, 1, [1, 0, 2])["granted"])
        self.assertFalse(deadlock.request(*self.state, 4, [3, 3, 0])["granted"])

    def test_deadlock_detected(self):
        d = self.det
        self.assertEqual(deadlock.detect(d["available"], d["allocation"], d["requests"]),
                         [1, 2, 3, 4])

    def test_no_deadlock(self):
        self.assertEqual(deadlock.detect([1], [[1], [0]], [[1], [0]]), [])


class DiskTests(unittest.TestCase):
    def test_textbook_totals(self):
        s = DATA["storage"]
        totals = [storage.disk_schedule(s["requests"], 53, 200, "up", a)["movement"]
                  for a in storage.ALGORITHMS]
        self.assertEqual(totals, [640, 236, 331, 382, 299, 322])

    def test_down_direction(self):
        res = storage.disk_schedule([10, 90], 50, 100, "down", "LOOK")
        self.assertEqual(res["path"], [50, 10, 90])

    def test_every_request_is_served(self):
        rng = random.Random(3)
        for _ in range(200):
            reqs = [rng.randint(0, 99) for _ in range(rng.randint(0, 10))]
            head, way = rng.randint(0, 99), rng.choice(["up", "down"])
            for algo in storage.ALGORITHMS:
                path = storage.disk_schedule(reqs, head, 100, way, algo)["path"][1:]
                for r in set(reqs):
                    self.assertGreaterEqual(path.count(r), reqs.count(r))


if __name__ == "__main__":
    unittest.main()
