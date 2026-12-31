import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.nec import ExecutionError, ReportError, parse_report, run


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
REFERENCE = EXAMPLES / "reference-dipole/reference/reference.out"
ARRAY = EXAMPLES / "two-element-parasitic-array/sweep81/018/result.out"


class ArchivedReports(unittest.TestCase):
    def test_reference_dipole(self):
        result, = parse_report(REFERENCE).calculations
        self.assertEqual(result.frequency_mhz, 7.05)
        self.assertAlmostEqual(abs(result.sources[0].impedance_ohm - (57.8923-49.9235j)), 0)
        self.assertAlmostEqual(result.power["input_power"], 0.0049532)
        self.assertEqual(result.power["efficiency"], 100)
        self.assertEqual(len(result.currents), 41)
        samples = result.patterns[0].samples
        self.assertEqual(len(samples), 91 * 360)
        with REFERENCE.with_name("pattern.csv").open(newline="") as stream:
            expected = next(csv.DictReader(stream))
        self.assertEqual(samples[0].gain_db[2], float(expected["total_dbi"]))
        self.assertAlmostEqual(abs(samples[0].e_phi), float(expected["e_phi_mag"]))

    def test_compact_resonance(self):
        path = EXAMPLES / "dipole-resonance/sweep/31/result.out"
        result, = parse_report(path).calculations
        self.assertEqual(result.sources[0].impedance_ohm, 86.1703+163.754j)
        self.assertEqual(result.currents, [])
        self.assertEqual(result.patterns, [])

    def test_parasitic_current(self):
        result, = parse_report(ARRAY).calculations
        self.assertEqual((result.sources[0].tag, result.sources[0].segment), (1, 41))
        self.assertEqual(len(result.currents), 162)
        row = next(row for row in result.currents if row.segment == 82)
        self.assertEqual(row.tag, 2)
        self.assertEqual(row.current_a, -6.4254e-5-5.6466e-5j)

    def test_nec5_doublets(self):
        twinlead = EXAMPLES / "doublet-100ft-twinlead"
        result, = parse_report(twinlead / "coated-641-3.55/result.out").calculations
        with (twinlead / "results.csv").open(newline="") as stream:
            row = next(csv.DictReader(stream))
        self.assertEqual(result.sources[0].impedance_ohm, complex(float(row["R"]), float(row["X"])))
        path = EXAMPLES / "doublet-system-optimization/nec-refinement/n641/length-0148.50/result.out"
        frequencies = [3.55, 5.357, 7.05, 10.12, 14.05, 18.08, 21.05, 24.92, 28.05]
        report = parse_report(path, expected_frequencies_mhz=frequencies)
        self.assertEqual(report.engine, "nec5")
        self.assertEqual(report.calculations[0].sources[0].impedance_ohm, 96.192+171.98j)
        self.assertEqual(report.calculations[1].sources[0].impedance_ohm, 751.70+1727.6j)

    def test_average_only(self):
        report = parse_report(EXAMPLES / "reference-dipole/reference_average/average.out")
        pattern, = report.calculations[0].patterns
        self.assertEqual(pattern.samples, [])
        self.assertEqual(pattern.average_gain_linear, 1.51731)

    def test_bad_reports(self):
        original = ARRAY.read_text()
        sample = next(line for line in original.splitlines() if "1.59055E+00" in line)
        current = next(line for line in original.splitlines() if "-6.4254E-05" in line)
        cases = {
            "malformed": "arbitrary text",
            "truncated": original.split("RUN TIME")[0],
            "diagnostic": "ERROR: failed\n" + original,
            "missing pattern row": original.replace(sample, ""),
            "duplicate pattern row": original.replace(sample, sample + "\n" + sample),
            "missing current row": original.replace(current, ""),
            "invalid impedance": original.replace("5.58648E+01", "1.58648E+01"),
            "invalid accepted power": original.replace("8.9497E-03", "9.9497E-03", 1),
        }
        with TemporaryDirectory() as directory:
            path = Path(directory) / "bad.out"
            with self.assertRaises(ReportError):
                parse_report(path)
            for case, contents in cases.items():
                with self.subTest(case=case):
                    path.write_text(contents)
                    with self.assertRaises(ReportError):
                        parse_report(path)
        with self.assertRaises(ReportError):
            parse_report(ARRAY, expected_frequencies_mhz=[7.05, 10.12])

    def test_missing_executable(self):
        with TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ExecutionError, "executable missing"):
                run(REFERENCE, job_root=directory, executable=Path(directory) / "missing.exe")
