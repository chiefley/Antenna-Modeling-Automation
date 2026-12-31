from itertools import product
import math
from threading import Barrier
import unittest

from src.optimization import (
    EvaluationError, bisect, evaluate_candidates, extremum_regions,
    golden_section, root_regions, uniform_points,
)


class ScalarSearches(unittest.TestCase):
    def test_bisection_crossings(self):
        for sign in (-1, 1):
            result = bisect(lambda x: sign * (x * x - 2), 0, 2, x_tol=1e-10, max_evaluations=50)
            self.assertEqual(result.status, "tolerance")
            self.assertLessEqual(result.interval[1] - result.interval[0], 1e-10)
            self.assertLess(abs(result.x - math.sqrt(2)), 1e-10)
            samples = dict(result.history)
            self.assertLess(math.copysign(1, samples[result.interval[0]]) *
                            math.copysign(1, samples[result.interval[1]]), 0)

    def test_exact_roots_and_boundaries(self):
        for root, count in ((0, 1), (1, 3), (2, 2)):
            result = bisect(lambda x: x - root, 0, 2, x_tol=.1, max_evaluations=5)
            self.assertEqual(result.status, "exact_zero")
            self.assertEqual(result.interval, (root, root))
            self.assertEqual((result.x, result.value, len(result.history)), (root, 0, count))
        with self.assertRaisesRegex(ValueError, "Invalid root bracket"):
            bisect(lambda x: x + 1, 0, 1, x_tol=.1, max_evaluations=5)

    def test_golden_minimum_maximum_and_boundaries(self):
        for sign in (-1, 1):
            calls = []
            def parabola(x):
                calls.append(x)
                return sign * (x - .7) ** 2
            result = golden_section(parabola, -2, 2, x_tol=1e-7, max_evaluations=45, maximize=sign < 0)
            self.assertEqual(result.status, "tolerance")
            self.assertAlmostEqual(result.x, .7, places=6)
            self.assertLessEqual(result.interval[1] - result.interval[0], 1e-7)
            self.assertEqual(calls, [x for x, _ in result.history])
            self.assertEqual(len(calls), len(set(calls)))
            self.assertLess(len(calls), 43)
        for maximize, endpoint in ((False, 0), (True, 1)):
            result = golden_section(lambda x: x, 0, 1, x_tol=.01, max_evaluations=25,
                                    maximize=maximize)
            self.assertEqual(result.status, "tolerance")
            self.assertEqual(result.x, endpoint)

    def test_limits_validation_and_nonfinite(self):
        for search in (bisect, golden_section):
            result = search(lambda x: x - .3, 0, 1, x_tol=.001, max_evaluations=3)
            self.assertEqual(result.status, "evaluation_limit")
            self.assertEqual(len(result.history), 3)
            self.assertEqual(len({x for x, _ in result.history}), 3)
            result = search(lambda x: -1 if x == 1 else 1, 1., math.nextafter(1., 2.),
                            x_tol=1e-25, max_evaluations=5)
            self.assertEqual(result.status, "precision_limit")
            for lower, upper, tolerance, budget in ((1, 0, .1, 5), (0, 1, 0, 5),
                    (0, math.inf, .1, 5), (0, 1, math.nan, 5), (0, 1, .1, 1)):
                with self.subTest(search=search.__name__, bounds=(lower, upper)), self.assertRaises(ValueError):
                    search(lambda x: x, lower, upper, x_tol=tolerance, max_evaluations=budget)
            with self.assertRaisesRegex(ValueError, "Nonfinite"):
                search(lambda x: math.nan, 0, 1, x_tol=.1, max_evaluations=5)
            with self.assertRaises(KeyError):
                search({}.__getitem__, 0, 1, x_tol=.1, max_evaluations=5)


class Sweeps(unittest.TestCase):
    def test_uniform_and_discrete(self):
        self.assertEqual(uniform_points(-1, 1, count=5), [-1, -.5, 0, .5, 1])
        with self.assertRaises(ValueError):
            uniform_points(1, math.nextafter(1, 2), count=3)
        cases = list(product([2, 7, 2], ["x", "y"]))
        expected = [(case, {"parameter": case}) for case in cases]
        for workers in (1, 3):
            self.assertEqual(evaluate_candidates(lambda x: {"parameter": x}, iter(cases),
                                                 max_workers=workers), expected)

    def test_parallel_and_failures(self):
        barrier = Barrier(2, timeout=5)
        def evaluate(x):
            if x < 2:
                barrier.wait()
            return x ** 2
        self.assertEqual(evaluate_candidates(evaluate, range(3), max_workers=2),
                         [(0, 0), (1, 1), (2, 4)])
        for workers in (1, 2):
            with self.assertRaises(EvaluationError) as context:
                evaluate_candidates(lambda x: 1 / x, [2, 0, 4], max_workers=workers)
            error = context.exception
            self.assertEqual((error.index, error.candidate), (1, 0))
            self.assertIsInstance(error.__cause__, ZeroDivisionError)
        with self.assertRaises(ValueError):
            evaluate_candidates(bool, [], max_workers=0)

    def test_root_and_extremum_regions(self):
        samples = list(enumerate([3, 0, 0, -2, 2, 4, 4, 2, 3]))
        self.assertEqual(root_regions(samples), [(1, 2), (3, 4)])
        self.assertEqual(extremum_regions(samples, maximize=True), [(0, 1), (4, 7), (7, 8)])
        self.assertEqual(extremum_regions(samples), [(2, 4), (6, 8)])
        self.assertEqual(extremum_regions(samples, maximize=True, include_boundaries=False), [(4, 7)])
        self.assertEqual(extremum_regions([(0, 1), (1, 1)]), [(0, 1)])
        self.assertEqual(root_regions([(0, 0)]), [(0, 0)])
        for invalid in ([(1, 2), (1, 3)], [(0, math.inf)], [(2, 1), (0, 1)]):
            with self.assertRaises(ValueError):
                root_regions(invalid)
