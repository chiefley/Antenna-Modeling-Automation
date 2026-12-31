"""Regression replays using only recorded solver evaluations and feedpoint data."""

from collections import defaultdict
import csv
from itertools import product
from pathlib import Path
import unittest

from src.circuits import OpenWireLine, ideal_transformer_impedance, terminal_voltage_rms
from src.optimization import bisect, evaluate_candidates, extremum_regions, golden_section, root_regions


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def rows(directory, file):
    with (EXAMPLES / directory / file).open(newline="") as stream:
        return list(csv.DictReader(stream))


def samples(records, parameter, value):
    return [(float(row[parameter]), float(row[value])) for row in records]


def replay(points):
    # Canonicalize last-bit differences between mathematically equal golden points.
    recorded = {round(x, 12): value for x, value in points}
    return lambda x: recorded[round(x, 12)]


class OptimizationRegressions(unittest.TestCase):
    def test_dipole_resonance_without_interpolating(self):
        directory = "dipole-resonance"
        coarse = samples(rows(directory, "sweep.csv"), "length_ft", "reactance_ohm")
        bracket, = root_regions(coarse)
        self.assertEqual(bracket, (68, 68.5))
        results = []
        for segments in (41, 81):
            trace = samples(rows(directory, f"bisection{segments}.csv"), "length_ft", "reactance_ohm")
            points = coarse + trace if segments == 41 else trace
            result = bisect(replay(points), *bracket, x_tol=.001, max_evaluations=20)
            self.assertEqual(result.status, "tolerance")
            results.append(result)
        first, fine = results
        self.assertAlmostEqual(first.x, 68.13477, places=5)
        self.assertAlmostEqual(fine.x, 68.12793, places=5)
        self.assertAlmostEqual(fine.value, -.00374028)
        self.assertGreater(first.x - fine.x, 6 * .001)
        golden_trace = samples(rows(directory, "golden41.csv"), "length_ft", "abs_reactance_ohm")
        golden = golden_section(replay([(x, abs(y)) for x, y in coarse] + golden_trace),
                                *bracket, x_tol=.001, max_evaluations=30)
        self.assertEqual(golden.status, "tolerance")
        self.assertAlmostEqual(golden.x, 68.13525, delta=.001)
        self.assertLess(golden.value, abs(first.value))

    def test_parasitic_array_search_by_direction(self):
        directory = "two-element-parasitic-array"
        bounds = []
        for direction, expected in (("east", .82), ("west", -80.60)):
            quantity = direction + "_field_dbi"
            coarse = samples(rows(directory, "sweep81.csv"), "reactance_ohm", quantity)
            coarse_peak = max(coarse, key=lambda pair: pair[1])
            bracket = next(region for region in extremum_regions(coarse, maximize=True)
                           if region[0] < coarse_peak[0] < region[1])
            bounds.append(bracket)
            trace = samples(rows(directory, f"opt_{direction}_81.csv"), "reactance_ohm", quantity)
            refined = golden_section(replay(coarse + trace), *bracket,
                                     x_tol=.25, max_evaluations=20, maximize=True)
            self.assertEqual(refined.status, "tolerance")
            # Compare the refined candidates against all coarse candidates, including endpoints.
            best = max(coarse + list(refined.history), key=lambda pair: pair[1])
            self.assertAlmostEqual(best[0], expected, delta=.25)
            self.assertGreaterEqual(best[1], max(coarse[0][1], coarse[-1][1]))
        self.assertNotEqual(*bounds)

    def test_multiband_constraints_and_separate_objectives(self):
        directory = "doublet-system-optimization"
        # One distinct electromagnetic model resolution feeds the entire electrical sweep.
        loads = defaultdict(list)
        for row in rows(directory, "final-antenna-inputs.csv"):
            self.assertEqual(int(row["segments"]), 641)
            loads[float(row["length"])].append(
                (float(row["f_MHz"]) * 1e6, complex(float(row["R"]), float(row["X"])))
            )
        archived = rows(directory, "final-configurations.csv")
        impedances = sorted({float(row["Z0"]) for row in archived})
        lines = {z: OpenWireLine.for_impedance(
            z, conductor_radius_m=.0445 * .0254 / 2, jacket_radius_m=.090 * .0254 / 2,
            relative_permittivity=2.3, conductivity_s_per_m=5.8e7, loss_tangent=.0002,
        ) for z in impedances}

        def evaluate(case):
            length, nominal_z, ratio = case
            bands = loads[length]
            self.assertEqual(len(bands), 9)
            delivered = [lines[nominal_z].at_frequency(f).evaluate(z, 22.86) for f, z in bands]
            tuner = [ideal_transformer_impedance(result.input_impedance_ohm, ratio) for result in delivered]
            return dict(min_R=min(z.real for z in tuner), max_Z=max(map(abs, tuner)),
                        max_loss=max(result.dissipative_loss_db for result in delivered),
                        max_V100=max(terminal_voltage_rms(z, 100) for z in tuner))

        calculated = dict(evaluate_candidates(evaluate, product(loads, impedances, (1, 4))))
        for row in archived:
            key = (float(row["length"]), float(row["Z0"]), int(row["ratio"]))
            for name, value in calculated[key].items():
                self.assertAlmostEqual(value, float(row[name]), places=8)
        feasible = [(case, result) for case, result in calculated.items()
                    if result["min_R"] >= 50 and result["max_loss"] <= 1]
        self.assertTrue(feasible)
        self.assertFalse(any(case[2] == 4 for case, _ in feasible))
        best_loss = min(feasible, key=lambda row: row[1]["max_loss"])
        best_voltage = min(feasible, key=lambda row: row[1]["max_V100"])
        self.assertNotEqual(best_loss[0], best_voltage[0])
        self.assertLess(best_loss[1]["max_loss"], best_voltage[1]["max_loss"])
        self.assertLess(best_voltage[1]["max_V100"], best_loss[1]["max_V100"])
