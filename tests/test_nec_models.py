from dataclasses import replace
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.nec import parse_report, run
from src.nec.model import (
    Geometry, Ground, Load, Model, Output, PatternGrid, Segment, Sweep, VoltageSource,
    compass_angles, feet, inches, insulated_wire, mhz, nec_angles, reflect, segments_for,
)


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
HISTORICAL_GROUND = Ground(13, 0.005)
FULL = PatternGrid(0, 0, 91, 360, 1, 1)


def dipole(length_ft, segments, *, output=Output()):
    geometry = Geometry()
    tip = (0, feet(length_ft) / 2, feet(75))
    wire = geometry.add_wire(reflect(tip, axis="y"), tip, radius_m=.001, segments=segments)
    return Model(geometry, (VoltageSource(wire.center()),), mhz(7.05), ground=HISTORICAL_GROUND,
                 output=output)


def parasitic_array():
    geometry = Geometry()
    # The reference deck rounded half-length to micrometers.
    for x in (feet(15), -feet(15)):
        geometry.add_wire((x, -10.382707, feet(75)), (x, 10.382707, feet(75)),
                          radius_m=.001, segments=81)
    driven, parasitic = geometry.wires
    return Model(geometry, (VoltageSource(driven.center()),), mhz(7.05),
                 loads=(Load.series_impedance(parasitic.center(), -320j),),
                 ground=HISTORICAL_GROUND,
                 output=Output(True, (PatternGrid(70, 0, phi_count=2, phi_step_deg=180),)))


def dropped_doublet(length_ft, segments, *, span_limit_ft=100):
    geometry = Geometry()
    insulation = insulated_wire(inches(.080) / 2, inches(.120) / 2, 2.3)
    span = feet(min(length_ft, span_limit_ft))
    drop = (feet(length_ft) - span) / 2
    tip = (0, span / 2, feet(75))
    wire = geometry.add_wire(reflect(tip, axis="y"), tip,
                             radius_m=insulation.radius_m, segments=segments)
    if drop:
        count = max(1, round(drop / (span / segments)))
        for end in (wire.start, wire.end):
            geometry.add_path((end, (end[0], end[1], end[2] - drop)),
                              radius_m=insulation.radius_m, segments=count)
    bands = (3.55, 5.357, 7.05, 10.12, 14.05, 18.08, 21.05, 24.92, 28.05)
    return Model(geometry, (VoltageSource(wire.center()),), tuple(map(mhz, bands)),
                 loads=tuple(Load.distributed_inductance(section, insulation.inductance_h_per_m)
                             for section in geometry.wires), ground=HISTORICAL_GROUND)


class ModelDecks(unittest.TestCase):
    def test_reference_structure_and_determinism(self):
        model = dipole(66, 41, output=Output(True, (FULL,)))
        deck = model.deck()
        self.assertEqual(deck, dipole(66, 41, output=Output(True, (FULL,))).deck())
        self.assertIn("GW 1 41 0 -10.0584 22.86 0 10.0584 22.86 0.001\n", deck)
        self.assertIn("EX 0 1 21 0 1 0\n", deck)
        self.assertIn("RP 0 91 360 1000 0 0 1 1 0\n", deck)
        self.assertNotIn("PT ", deck)
        self.assertTrue(deck.endswith("EN\n"))
        self.assertNotEqual(deck, dipole(75, 81, output=model.output).deck())

    def test_geometry_and_refs(self):
        geometry = Geometry()
        wire = geometry.add_wire((0, 0, 1), (1, 0, 1), radius_m=.001, segments=3, tag=12)
        path = geometry.add_path((wire.end, (1, 1, 1), (1, 1, 2)), radius_m=.001,
                                 segments=(5, 7))
        self.assertEqual([w.tag for w in path], [13, 14])
        self.assertEqual(path[0].end, path[1].start)
        self.assertEqual(geometry.global_segment(path[1].center()), 12)
        with self.assertRaises(ValueError):
            geometry.add_path(((0, 0, 0), (1, 0, 0), (1, 0, 0)), radius_m=.001, segments=3)
        self.assertEqual(len(geometry.wires), 3)

    def test_invalid_geometry_and_references(self):
        geometry = Geometry()
        for end, radius, segments in (((0, 0, 0), .01, 1), ((0, 1, 0), 0, 1),
                                      ((0, 1, 0), .01, 1.5), ((0, math.nan, 0), .01, 1)):
            with self.subTest(end=end, radius=radius, segments=segments), self.assertRaises(ValueError):
                geometry.add_wire((0, 0, 0), end, radius_m=radius, segments=segments)
        geometry.add_wire((0, 0, 0), (0, 1, 0), radius_m=.01, segments=2)
        with self.assertRaises(ValueError):
            geometry.add_wire((0, 0, 0), (0, 1, 0), radius_m=.01, segments=2, tag=1)
        with self.assertRaises(ValueError):
            geometry.wires[0].center()
        for reference in (Segment(20, 1), Segment(1, 3)):
            with self.assertRaises(ValueError):
                Model(geometry, (VoltageSource(reference),), mhz(7)).deck()
        with self.assertRaises(ValueError):
            replace(dipole(66, 41), loads=(Load.series_impedance(Segment(1, 42), 4j),)).deck()

    def test_units_angles_and_segmentation(self):
        self.assertAlmostEqual(feet(1), 12 * inches(1))
        self.assertEqual(mhz(7.05), 7050000)
        self.assertEqual(segments_for(10, 2.5), 4)
        self.assertEqual(segments_for(10, 2.5, odd=True), 5)
        for azimuth, phi in ((0, 90), (90, 0), (180, 270), (270, 180)):
            self.assertEqual(nec_angles(azimuth, 20), (70, phi))
            self.assertEqual(compass_angles(70, phi), (azimuth, 20))
        with self.assertRaises(ValueError):
            PatternGrid(90, 0, theta_count=2, theta_step_deg=100)
        with self.assertRaises(ValueError):
            nec_angles(0, 91)

    def test_frequency_output_and_loads(self):
        model = dipole(66, 41)
        wire, = model.geometry.wires
        model.loads = (Load.series_rlc(wire.segment(10), resistance_ohm=3, inductance_h=1e-6,
                                       capacitance_f=1e-9), Load.series_impedance(wire.center(), -5j))
        model.frequency_hz = Sweep(mhz(7), 3, mhz(.1))
        model.ground = None
        deck = model.deck()
        for line in ("GE 0", "LD 0 1 10 10 3 1e-06 1e-09", "LD 4 1 21 21 0 -5",
                     "PT -1", "FR 0 3 0 0 7 0.1", "XQ"):
            self.assertIn(line + "\n", deck)
        self.assertNotIn("GN ", deck)
        model.output = Output(patterns=(PatternGrid.direction(90, 20, range_m=100), FULL))
        deck = model.deck()
        self.assertEqual(deck.count("FR 0 1"), 3)
        self.assertEqual(deck.count("RP 0 1 1 1000 70 0 0 0 100"), 3)
        self.assertEqual(deck.count("RP 0 91 360"), 3)
        self.assertIn("GN 2 0 0 0 17 0.007", Model(model.geometry, model.sources, mhz(7)).deck())
        for invalid in ((), -1, math.inf):
            with self.assertRaises(ValueError):
                replace(model, frequency_hz=invalid).deck()

    def test_doublet_dimensions_and_insulation(self):
        model = dropped_doublet(148.5, 641)
        top, left, right = model.geometry.wires
        self.assertEqual((top.segments, left.segments, right.segments), (641, 155, 155))
        self.assertEqual((top.start, top.end), (left.start, right.start))
        self.assertAlmostEqual(math.dist(top.start, top.end), feet(100))
        self.assertAlmostEqual(left.end[2], 15.4686)
        self.assertAlmostEqual(top.radius_m, .001277684276, places=12)
        self.assertAlmostEqual(model.loads[0].values[1], 4.5835186134e-8, places=18)
        self.assertEqual(len(model.frequencies_hz()), 9)
        self.assertEqual(len(dropped_doublet(100, 641).geometry.wires), 1)


@unittest.skipUnless(os.environ.get("NEC_LIVE") == "1", "set NEC_LIVE=1 to launch solvers")
class LiveModels(unittest.TestCase):
    def solve(self, model, engine):
        with TemporaryDirectory() as temp:
            path = model.write(Path(temp) / "generated.nec")
            job = run(path, job_root=temp, engine=engine,
                      expected_frequencies_mhz=[f / 1e6 for f in model.frequencies_hz()])
            self.assertEqual(job.version, {"nec5": "x13", "nec2dxs": "Build 2.7"}[engine])
            return job.report.calculations

    def compare(self, model, reference_path, engine):
        actual = self.solve(model, engine)
        reference = parse_report(EXAMPLES / reference_path)
        self.assertEqual(reference.engine, engine)
        self.assertEqual(len(actual), len(reference.calculations))
        for result, expected in zip(actual, reference.calculations):
            self.assertEqual(result.frequency_mhz, expected.frequency_mhz)
            self.assertEqual(len(result.sources), len(expected.sources))
            for source, baseline in zip(result.sources, expected.sources):
                self.assertLess(abs(source.impedance_ohm - baseline.impedance_ohm),
                                max(0.002, abs(baseline.impedance_ohm) * .0002))
            self.assertEqual(len(result.currents), len(expected.currents))
            for row, baseline in zip(result.currents, expected.currents):
                self.assertEqual((row.tag, row.segment), (baseline.tag, baseline.segment))
                self.assertLess(abs(row.current_a - baseline.current_a), 2e-7)
            self.assertEqual(len(result.patterns), len(expected.patterns))
            for pattern, baseline in zip(result.patterns, expected.patterns):
                self.assertEqual(len(pattern.samples), len(baseline.samples))
                for sample, target in zip(pattern.samples, baseline.samples):
                    self.assertEqual((sample.theta_deg, sample.phi_deg),
                                     (target.theta_deg, target.phi_deg))
                    self.assertLessEqual(abs(sample.gain_db[2] - target.gain_db[2]), .021)

    def test_reference_dipole_and_resonance(self):
        self.compare(dipole(66, 41, output=Output(True, (FULL,))),
                     "reference-dipole/reference/reference.out", "nec2dxs")
        self.compare(dipole(75, 41), "dipole-resonance/sweep/31/result.out", "nec2dxs")
        self.compare(dipole(66, 81, output=Output(True, (FULL,))),
                     "reference-dipole/segments81/segments81.out", "nec2dxs")

    def test_loaded_parasitic_array(self):
        self.compare(parasitic_array(), "two-element-parasitic-array/sweep81/018/result.out", "nec2dxs")

    def test_doublets(self):
        self.compare(dropped_doublet(148.5, 641),
                     "doublet-system-optimization/nec-refinement/n641/length-0148.50/result.out", "nec5")
        model = replace(dropped_doublet(100, 641), frequency_hz=mhz(3.55))
        self.compare(model, "doublet-100ft-twinlead/coated-641-3.55/result.out", "nec5")

    def test_loading_sweep_and_multiple_patterns(self):
        model = replace(dipole(66, 41), ground=None, frequency_hz=Sweep(mhz(6), 2, mhz(2)))
        location = model.sources[0].location
        baseline = self.solve(model, "nec5")
        for load, expected in ((Load.series_impedance(location, 22 + 30j), [22 + 30j] * 2),
                               (Load.series_rlc(location, resistance_ohm=22, inductance_h=1e-6,
                                                capacitance_f=1e-9),
                                [22 + 1j * (w * 1e-6 - 1 / (w * 1e-9)) for w in
                                 (2 * math.pi * f for f in model.frequencies_hz())])):
            loaded = self.solve(replace(model, loads=(load,)), "nec5")
            for actual, bare, delta in zip(loaded, baseline, expected):
                change = actual.sources[0].impedance_ohm - bare.sources[0].impedance_ohm
                self.assertLess(abs(change - delta), .05)
        model.output = Output(patterns=(PatternGrid.direction(90, 20, range_m=100),
                                        PatternGrid(60, 0, phi_count=4, phi_step_deg=90)))
        for result in self.solve(model, "nec5"):
            self.assertEqual([len(p.samples) for p in result.patterns], [1, 4])
            self.assertEqual(result.patterns[0].range_m, 100)

    def test_finite_conductivity(self):
        model = replace(dipole(66, 41), ground=None)
        wire, = model.geometry.wires
        for engine in ("nec5", "nec2dxs"):
            bare, = self.solve(model, engine)
            copper, = self.solve(replace(model, loads=(Load.conductivity(wire, 5.8e7),)), engine)
            loss = "wire_loss" if engine == "nec5" else "structure_loss"
            self.assertEqual(bare.power[loss], 0)
            self.assertGreater(copper.power[loss], 0)
            self.assertLess(copper.power["efficiency"], bare.power["efficiency"])
            self.assertGreater(copper.sources[0].impedance_ohm.real,
                               bare.sources[0].impedance_ohm.real)

    def test_multiple_sources_and_tag_relative_locations(self):
        geometry = Geometry()
        first = geometry.add_wire((2, -9, 12), (2, 9, 12), radius_m=.001, segments=21, tag=8)
        second = geometry.add_wire((-2, -9, 12), (-2, 9, 12), radius_m=.001, segments=21, tag=3)
        model = Model(geometry, (VoltageSource(first.center()), VoltageSource(second.center(), .5j)),
                      mhz(7.05), ground=None, output=Output(segment_currents=True))
        for engine in ("nec5", "nec2dxs"):
            result, = self.solve(model, engine)
            sources = {source.tag: source for source in result.sources}
            for wire, volts in ((first, 1), (second, .5j)):
                self.assertEqual(sources[wire.tag].voltage_v, volts)
                self.assertEqual(sources[wire.tag].segment, geometry.global_segment(wire.center()))
            self.assertEqual(len(result.currents), 42)
