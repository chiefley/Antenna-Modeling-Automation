from dataclasses import replace
import math
from pathlib import Path
import unittest

from src.nec import parse_report
from src.nec.model import compass_angles, nec_angles
from src.nec.patterns import (
    AngularRegion, PatternError, azimuth_cut, compare_patterns, directional_difference_db,
    elevation_cut, field_gain_dbi, front_to_back_db, gain_improvement_db, maximum_gain_difference,
    sample_at, sample_at_nec, sampled_peak, samples_at, select_samples, total_gain_db,
    upper_hemisphere_fraction,
)
from src.nec.report import Pattern, PatternSample


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def sample(theta, phi, db=0, field=1j):
    return PatternSample(theta, phi, (db - 10, db, db), 0, 0, "LINEAR", 0j, field)


def hemisphere(step, *, end=False, rotation=0):
    return Pattern(gain_kind="power", samples=[
        sample(theta, phi + rotation)
        for theta in range(0, 91, step) for phi in range(0, 360 + int(end), step)
    ])


def calculation(relative_path):
    return parse_report(EXAMPLES / relative_path).calculations[0]


class AnalyticalPatterns(unittest.TestCase):
    def setUp(self):
        self.pattern = Pattern(gain_kind="power", samples=[
            sample(70, 0, 4), sample(70, 90, 2), sample(70, 180, -3),
            sample(70, 270, 3), sample(30, 0, 4, 2j), sample(90, 0, 0),
        ])

    def test_directions_and_cuts(self):
        for azimuth, phi in ((0, 90), (90, 0), (180, 270), (270, 180)):
            with self.subTest(azimuth=azimuth):
                self.assertEqual(nec_angles(azimuth, 20), (70, phi))
                self.assertEqual(compass_angles(70, phi), (azimuth, 20))
        self.assertIs(sample_at_nec(self.pattern, 70, 360), sample_at(self.pattern, 450, 20))
        self.assertEqual([s.phi_deg for s in azimuth_cut(self.pattern, 20)], [90, 0, 270, 180])
        self.assertEqual([s.theta_deg for s in elevation_cut(self.pattern, 90)], [90, 70, 30])
        self.assertEqual([s.gain_db[2] for s in samples_at(self.pattern, ((270, 20), (90, 60)))],
                         [-3, 4])
        for call in (lambda: sample_at(self.pattern, 89.999, 20),
                     lambda: azimuth_cut(self.pattern, 21),
                     lambda: elevation_cut(self.pattern, 91)):
            with self.assertRaises(PatternError):
                call()

    def test_regions_peaks_and_differences(self):
        region = AngularRegion(elevation_deg=(19, 21), azimuth_deg=(270, 90))
        self.assertEqual([s.phi_deg for s in select_samples(self.pattern, region)], [0, 90, 180])
        self.assertEqual(sampled_peak(self.pattern).theta_deg, 70)
        self.assertEqual(sampled_peak(self.pattern, field_tiebreak=True).theta_deg, 30)
        self.assertEqual(sampled_peak(self.pattern, region=region, field_tiebreak=True).theta_deg, 70)
        self.assertEqual(front_to_back_db(self.pattern, (90, 20), (270, 20)), 7)
        self.assertEqual(directional_difference_db(self.pattern, (0, 20), (180, 20)), -1)

    def test_comparison_alignment_and_threshold(self):
        rows = list(reversed(self.pattern.samples))
        rows[-1] = sample(70, 360, 5)
        rows[-3] = sample(70, 180, -90)
        other = Pattern(gain_kind="power", gain_basis="major_minor", samples=rows)
        self.assertEqual(gain_improvement_db(other, self.pattern, 90, 20), 1)
        self.assertEqual(maximum_gain_difference(compare_patterns(other, self.pattern)).delta_db, -87)
        pairs = compare_patterns(other, self.pattern, reference_floor_db=0)
        self.assertEqual(maximum_gain_difference(pairs).delta_db, 1)
        cut = AngularRegion(elevation_deg=(20, 20))
        self.assertEqual(len(compare_patterns(other, self.pattern, region=cut)), 4)
        with self.assertRaises(PatternError):
            compare_patterns(replace(other, samples=other.samples[:-1]), self.pattern)
        with self.assertRaises(PatternError):
            compare_patterns(replace(other, gain_kind="directivity"), self.pattern)
        with self.assertRaises(PatternError):
            compare_patterns(other, self.pattern, reference_floor_db=6)
        self.assertTrue(all(pair.delta_db == 0 for pair in compare_patterns(self.pattern, self.pattern)))

    def test_mirrored_scalar_patterns(self):
        for axis, mapping in (
            ("x", lambda t, p: (t, (180 - p) % 360)),
            ("y", lambda t, p: (t, -p % 360)),
            ("z", lambda t, p: (180 - t, p)),
        ):
            with self.subTest(axis=axis):
                reflected = replace(self.pattern, samples=[
                    sample(*mapping(s.theta_deg, s.phi_deg), s.gain_db[2])
                    for s in self.pattern.samples
                ])
                pairs = compare_patterns(reflected, self.pattern, mirror_axis=axis)
                self.assertEqual(maximum_gain_difference(pairs).delta_db, 0)

    def test_field_normalization(self):
        accepted_w = 2.5
        eta = 376.730313668
        expected = 2.0
        coefficient = math.sqrt(expected * eta * accepted_w / (2 * math.pi))
        row = replace(sample(70, 0), e_theta=coefficient / math.sqrt(2),
                      e_phi=1j * coefficient / math.sqrt(2))
        target_db = 10 * math.log10(expected)
        self.assertAlmostEqual(field_gain_dbi(self.pattern, row, accepted_w), target_db)
        explicit = replace(self.pattern, range_m=100)
        finite_row = replace(row, e_theta=row.e_theta / 100, e_phi=row.e_phi / 100)
        self.assertAlmostEqual(field_gain_dbi(explicit, finite_row, accepted_w), target_db)
        self.assertEqual(field_gain_dbi(explicit, sample(70, 0, field=0j), accepted_w), -math.inf)
        with self.assertRaises(PatternError):
            field_gain_dbi(self.pattern, row, 0)
        with self.assertRaises(PatternError):
            field_gain_dbi(replace(self.pattern, gain_kind="directivity"), row, accepted_w)

    def test_integration_convergence_and_seam(self):
        coarse = upper_hemisphere_fraction(hemisphere(30))
        fine = upper_hemisphere_fraction(hemisphere(15))
        finer = upper_hemisphere_fraction(hemisphere(5))
        self.assertGreater(coarse, .48)
        self.assertAlmostEqual(finer, .5, delta=.0004)
        self.assertAlmostEqual((.5 - coarse) / (.5 - fine), 4, delta=.05)
        self.assertAlmostEqual(fine, upper_hemisphere_fraction(hemisphere(15, end=True, rotation=7)))

    def test_missing_duplicate_incomplete_data(self):
        pattern = hemisphere(15)
        for invalid in (replace(pattern, samples=pattern.samples[1:]),
                        replace(pattern, samples=pattern.samples + pattern.samples[:1]),
                        replace(pattern, samples=pattern.samples + [sample(0, 360, 2)]),
                        replace(pattern, gain_kind="directivity"), self.pattern):
            with self.subTest(kind=invalid.gain_kind, size=len(invalid.samples)):
                with self.assertRaises(PatternError):
                    upper_hemisphere_fraction(invalid)
        with self.assertRaises(PatternError):
            sampled_peak(Pattern())


class ArchivedPatterns(unittest.TestCase):
    def test_reference_dipole_and_lower_variant(self):
        for name, peak, elevation, broadside, fraction in (
            ("reference", 7.90, 26, 7.43, .7586),
            ("lower_height", 6.20, 39, 3.88, .8036),
        ):
            with self.subTest(name=name):
                result = calculation(f"reference-dipole/{name}/{name}.out")
                pattern, = result.patterns
                best = sampled_peak(pattern, field_tiebreak=True)
                self.assertEqual(best.gain_db[2], peak)
                self.assertEqual(compass_angles(best.theta_deg, best.phi_deg)[1], elevation)
                self.assertEqual(total_gain_db(pattern, 90, 20), broadside)
                integrated = upper_hemisphere_fraction(pattern)
                self.assertAlmostEqual(integrated, fraction, delta=.00005)
                average = calculation(f"reference-dipole/{name}_average/average.out")
                self.assertAlmostEqual(integrated, average.patterns[0].average_gain_linear / 2,
                                       delta=.0002)
                self.assertEqual(result.power["efficiency"], 100)
                self.assertLess(integrated, .85)

    def test_resonance_comparison(self):
        original = calculation("dipole-resonance/patterns/original_66ft_41/result.out").patterns[0]
        tuned = calculation("dipole-resonance/patterns/resonant_81/result.out").patterns[0]
        self.assertEqual(sampled_peak(original).gain_db[2], 7.90)
        self.assertEqual(sampled_peak(tuned).gain_db[2], 7.93)
        self.assertEqual(total_gain_db(original, 90, 20), 7.43)
        self.assertEqual(total_gain_db(tuned, 90, 20), 7.46)
        pairs = compare_patterns(tuned, original, reference_floor_db=-40)
        self.assertAlmostEqual(abs(maximum_gain_difference(pairs).delta_db), .12)

    def test_parasitic_array_directions_and_mirrors(self):
        directory = "two-element-parasitic-array"
        directions = ((90, 20), (270, 20))
        single = calculation(f"{directory}/patterns/81_single/result.out").patterns[0]
        self.assertEqual(tuple(s.gain_db[2] for s in samples_at(single, directions)), (7.46, 7.46))
        for direction, compact, gains, improvement, fb in (
            ("east", "opt_east_81/08", (11.36, 3.38), 3.90, 7.98),
            ("west", "opt_west_81/12", (7.81, 9.92), 2.46, 2.11),
        ):
            with self.subTest(direction=direction):
                full = calculation(f"{directory}/patterns/81_{direction}/result.out")
                selected = calculation(f"{directory}/{compact}/result.out")
                pattern, = full.patterns
                self.assertEqual(tuple(s.gain_db[2] for s in samples_at(pattern, directions)), gains)
                chosen = samples_at(selected.patterns[0], directions)
                self.assertEqual(len(selected.patterns[0].samples), 2)
                self.assertEqual(tuple(sample.gain_db[2] for sample in chosen), gains)
                for data in (full, selected):
                    for row in samples_at(data.patterns[0], directions):
                        derived = field_gain_dbi(data.patterns[0], row, data.power["input_power"])
                        self.assertAlmostEqual(derived, row.gain_db[2], delta=.012)
                forward, back = directions if direction == "east" else directions[::-1]
                self.assertAlmostEqual(gain_improvement_db(pattern, single, *forward), improvement)
                self.assertAlmostEqual(front_to_back_db(pattern, forward, back), fb)
                mirror = calculation(f"{directory}/patterns/81_mirror_{direction}/result.out").patterns[0]
                pairs = compare_patterns(mirror, pattern, mirror_axis="x")
                self.assertEqual(len(pairs), 32760)
                self.assertLessEqual(abs(maximum_gain_difference(pairs).delta_db), .011)
