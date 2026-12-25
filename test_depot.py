import csv
import itertools
import random
import unittest
from pathlib import Path
from io import StringIO
from unittest.mock import Mock
from depot import schedule, run


class DispatchTests(unittest.TestCase):
    def test_against_exhaustive_search(self):
        rng = random.Random(2026)
        for _ in range(100):
            base = [rng.randrange(6) for t in range(4)]
            pv = [rng.randrange(6) for t in range(4)]
            fleet, choices = [], []
            for name in "AB":
                a = rng.randrange(4)
                d = rng.randint(a+1, 4)
                k = rng.randint(1, 2)
                e = rng.randint(0, k*(d-a))
                fleet.append((name, a, d, e, k))
                choices.append([(0,)*a + row + (0,)*(4-d)
                                for row in itertools.product(range(k+1), repeat=d-a)
                                if sum(row) == e])
            best = min(max(max(0, x-y+i+j) for x,y,i,j in zip(base,pv,u,v))
                       for u,v in itertools.product(*choices))
            before, after, plan = schedule(base, pv, fleet)
            self.assertEqual(max(after), best)
            self.assertLessEqual(best, max(before))
            for name, allowed in zip("AB", choices):
                self.assertIn(tuple(plan[name]), allowed)

    def test_example(self):
        root = Path(__file__).resolve().parent
        path = Mock()
        stream = StringIO()
        path.open.return_value.__enter__ = Mock(return_value=stream)
        path.open.return_value.__exit__ = Mock(return_value=False)
        run(root, path)
        data = stream.getvalue().replace("\r\n", "\n")
        self.assertEqual(data, (root/"example.csv").read_text())
        rows = list(csv.DictReader(data.splitlines()))
        self.assertEqual(max(int(r["optimized_grid_kw"]) for r in rows), 91)
        self.assertEqual(max(int(r["immediate_grid_kw"]) for r in rows), 170)
        for ev in csv.DictReader((root/"fleet.csv").read_text(encoding="utf-8-sig").splitlines()):
            powers = [int(r["kw_"+ev["id"]]) for r in rows]
            self.assertEqual(sum(powers), int(ev["kwh"]))
            for t, value in enumerate(powers):
                available = int(ev["arrival"]) <= t < int(ev["departure"])
                self.assertTrue(0 <= value <= (int(ev["kw"]) if available else 0))

    def test_rerouting(self):
        self.assertEqual(schedule([0,0],[0,0],[("A",0,2,1,1),("B",0,1,1,1)])[1], [1,1])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            schedule([0],[0],[("A",0,1,12,11)])

    def test_surplus(self):
        self.assertEqual(schedule([0],[5],[("A",0,1,4,5)])[1], [0])


if __name__ == "__main__":
    unittest.main()
