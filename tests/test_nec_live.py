from concurrent.futures import ThreadPoolExecutor
import cmath
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.nec import DEFAULT_EXECUTABLES, ExecutionError, run


REFERENCE = Path(__file__).resolve().parents[1] / "examples/reference-dipole/reference/reference.nec"
FULL = "RP 0 91 360 1000 0 0 1 1"
SELECTED = "RP 0 2 2 1000 60 0 10 90 100"


@unittest.skipUnless(os.environ.get("NEC_LIVE") == "1", "set NEC_LIVE=1 to launch solvers")
class LiveSolvers(unittest.TestCase):
    def test_nec5_patterns_and_parallel_jobs(self):
        with TemporaryDirectory() as directory, ThreadPoolExecutor(2) as pool:
            root = Path(directory)
            selected = root / "selected.nec"
            selected.write_text(REFERENCE.read_text().replace(FULL, SELECTED), encoding="ascii")
            full_job = pool.submit(run, REFERENCE, job_root=root)
            selected_job = pool.submit(run, selected, job_root=root)
            full, chosen = full_job.result(), selected_job.result()
            self.assertNotEqual(full.directory, chosen.directory)
            for job in (full, chosen):
                self.assertEqual(job.version, "x13")
                for name in ("model.nec", "console.txt", "result.out", "job.json"):
                    self.assertTrue((job.directory / name).is_file())
                result, = job.report.calculations
                self.assertEqual(len(result.currents), 41)
                self.assertAlmostEqual(abs(result.sources[0].impedance_ohm - (58.10-53.136j)), 0)
            full_pattern, = full.report.calculations[0].patterns
            selected_pattern, = chosen.report.calculations[0].patterns
            self.assertEqual(len(full_pattern.samples), 32760)
            self.assertEqual(len(selected_pattern.samples), 4)
            self.assertEqual(selected_pattern.range_m, 100)
            full_sample = next(s for s in full_pattern.samples if (s.theta_deg, s.phi_deg) == (60, 0))
            first = selected_pattern.samples[0]
            self.assertEqual(first.gain_db, full_sample.gain_db)
            self.assertAlmostEqual(first.gain_db[2], 7.64)
            propagation = cmath.rect(0.01, math.radians(-126.56))
            self.assertLess(abs(first.e_phi - propagation * full_sample.e_phi), 3e-6)

    def test_nec5_multifrequency_pattern_reuse(self):
        with TemporaryDirectory() as directory:
            deck = Path(directory) / "sweep.nec"
            deck.write_text(REFERENCE.read_text().replace(FULL, SELECTED + "\nRP 0 1 1 1000 70 30")
                            .replace("FR 0 1 0 0 7.05 0", "FR 0 2 0 0 7.05 .1"), encoding="ascii")
            job = run(deck, job_root=directory, expected_frequencies_mhz=[7.05, 7.15])
            self.assertEqual([[len(p.samples) for p in r.patterns] for r in job.report.calculations],
                             [[4], [4, 1]])

    def test_nec5_timeout_and_invalid_deck(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(ExecutionError) as timeout:
                run(REFERENCE, job_root=directory, timeout=0.0001)
            self.assertTrue((timeout.exception.job_dir / "console.txt").is_file())
            self.assertTrue((timeout.exception.job_dir / "job.json").is_file())
            bad = Path(directory) / "bad.nec"
            bad.write_text("CM invalid\nCE\nZZ\nEN\n", encoding="ascii")
            with self.assertRaises(ExecutionError):
                run(bad, job_root=directory)

    @unittest.skipUnless(DEFAULT_EXECUTABLES["nec2dxs"].is_file(), "NEC2DXS executable missing")
    def test_nec2dxs_stdin(self):
        with TemporaryDirectory() as directory:
            deck = Path(directory) / "compact.nec"
            deck.write_text(REFERENCE.read_text().replace(FULL, "PT -1\nXQ"), encoding="ascii")
            job = run(deck, job_root=directory, engine="nec2dxs")
            self.assertEqual(job.version, "Build 2.7")
            self.assertEqual(job.report.calculations[0].sources[0].impedance_ohm, 57.8923-49.9235j)
