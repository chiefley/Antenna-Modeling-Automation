import csv
import math
from pathlib import Path
import unittest

from src.circuits import (
    C_M_PER_S, OpenWireLine, TabulatedLine, TransmissionLine,
    ideal_transformer_impedance, reflection_coefficient, swr,
    terminal_current_rms, terminal_voltage_rms,
)


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
LENGTH_M = 75 * 0.3048
MATERIAL = dict(conductor_radius_m=.0445 * .0254 / 2, jacket_radius_m=.090 * .0254 / 2,
                relative_permittivity=2.3, loss_tangent=.0002)


class CircuitAnalysis(unittest.TestCase):
    def test_zero_length_and_quarter_wave(self):
        line = TransmissionLine(1e6, .01 + .2j, 50 - 2j)
        load = 100 + 25j
        zero = line.evaluate(load, 0)
        self.assertEqual(zero.input_impedance_ohm, load)
        self.assertEqual((zero.matched_attenuation_db, zero.dissipative_loss_db,
                          zero.delivered_fraction), (0, 0, 1))
        lossless = TransmissionLine(1e6, .2j, 50)
        result = lossless.evaluate(load, math.pi / (2 * .2))
        self.assertAlmostEqual(result.input_impedance_ohm, 50 ** 2 / load)
        self.assertEqual(result.delivered_fraction, 1)
        self.assertEqual(lossless.input_impedance(0, 0), 0)
        self.assertAlmostEqual(lossless.input_impedance(25j, math.pi / (2 * .2)), -100j)

    def test_matched_lossy_and_extreme_length(self):
        line = TransmissionLine(1e6, .01 + .2j, 50 - 2j)
        for length in (12.5, 100_000):
            result = line.evaluate(line.characteristic_impedance_ohm, length)
            self.assertAlmostEqual(result.input_impedance_ohm, 50 - 2j)
            self.assertAlmostEqual(result.dissipative_loss_db, 20 / math.log(10) * .01 * length)
            self.assertAlmostEqual(result.dissipative_loss_db, result.matched_attenuation_db)
            self.assertEqual(result.delivered_fraction, 10 ** (-result.dissipative_loss_db / 10))

    def test_rlgc_against_integrated_distributed_loss(self):
        # Independently integrate the telegrapher ODE from the load toward the input,
        # accumulating resistive and dielectric dissipation as a third state.
        frequency = 7.05e6
        r, l, g, c = .34, 1.6e-6, 5.9e-9, 7.8e-12
        series, shunt = r + 1j * math.tau * frequency * l, g + 1j * math.tau * frequency * c
        load = 344.61 + 1026.4j
        line = TransmissionLine.from_rlgc(frequency, r_ohm_per_m=r, l_h_per_m=l,
                                          g_s_per_m=g, c_f_per_m=c)
        self.assertNotEqual(line.characteristic_impedance_ohm.imag, 0)

        def derivative(state):
            voltage, current, _ = state
            return series * current, shunt * voltage, r * abs(current) ** 2 + g * abs(voltage) ** 2

        def advance(state, slope, step):
            return tuple(value + step * change for value, change in zip(state, slope))

        steps = 2048
        step = LENGTH_M / steps
        state = (load, 1 + 0j, 0.0)
        for _ in range(steps):
            a = derivative(state)
            b = derivative(advance(state, a, step / 2))
            c = derivative(advance(state, b, step / 2))
            d = derivative(advance(state, c, step))
            slope = tuple((p + 2 * q + 2 * t + u) / 6 for p, q, t, u in zip(a, b, c, d))
            state = advance(state, slope, step)
        voltage, current, dissipated = state
        result = line.evaluate(load, LENGTH_M)
        self.assertGreater(dissipated, 0)
        self.assertTrue(math.isclose((voltage * current.conjugate()).real - load.real,
                                     dissipated, rel_tol=2e-9))
        self.assertAlmostEqual(result.input_impedance_ohm, voltage / current, places=7)
        ratio = 1 + dissipated / load.real
        self.assertAlmostEqual(result.dissipative_loss_db, 10 * math.log10(ratio), places=9)
        self.assertAlmostEqual(result.delivered_fraction, 1 / ratio, places=10)

    def test_rf_quantities_and_transformer_conservation(self):
        self.assertAlmostEqual(reflection_coefficient(100, 50), 1 / 3)
        self.assertAlmostEqual(swr(100, 50), 2)
        self.assertEqual(swr(25j, 50), math.inf)
        self.assertAlmostEqual(terminal_current_rms(50, 100), math.sqrt(2))
        self.assertAlmostEqual(terminal_voltage_rms(50, 100), math.sqrt(5000))
        load = 100 + 75j
        seen = ideal_transformer_impedance(load, 4)
        self.assertEqual(seen, 25 + 18.75j)
        for impedance in (load, seen):
            current = terminal_current_rms(impedance, 100)
            voltage = terminal_voltage_rms(impedance, 100)
            self.assertAlmostEqual(voltage * current * impedance.real / abs(impedance), 100)
        self.assertAlmostEqual(terminal_voltage_rms(seen, 100), terminal_voltage_rms(load, 100) / 2)
        self.assertAlmostEqual(terminal_current_rms(seen, 100), terminal_current_rms(load, 100) * 2)

    def test_tabulated_line(self):
        cable = TabulatedLine(50, .8, [(2e6, .01), (4e6, .05)])
        for hz, expected in ((2e6, .01), (3e6, .03), (4e6, .05)):
            line = cable.at_frequency(hz)
            self.assertAlmostEqual(line.matched_attenuation_db(10), expected * 10)
            self.assertAlmostEqual(line.phase_velocity_m_per_s, .8 * C_M_PER_S)
        for hz in (1e6, 5e6):
            with self.assertRaises(ValueError):
                cable.at_frequency(hz)

    def test_open_wire_spacing_and_bare_pair(self):
        line = OpenWireLine.for_impedance(450, conductivity_s_per_m=5.8e7, **MATERIAL)
        self.assertAlmostEqual(line.spacing_m, .02956584823740476)
        self.assertAlmostEqual(line.lossless_velocity_factor, .9483632614270258)
        self.assertAlmostEqual(line.nominal_impedance_ohm, 450)
        self.assertTrue(0 < line.dielectric_energy_fraction < 1)
        bare = OpenWireLine(.001, .001, 1, .02, 5.8e7, 0)
        self.assertAlmostEqual(bare.lossless_velocity_factor, 1)
        self.assertEqual(bare.dielectric_energy_fraction, 0)

    def test_invalid_inputs(self):
        line = TransmissionLine(1e6, .2j, 50)
        invalid = (
            lambda: TransmissionLine(0, .2j, 50),
            lambda: TransmissionLine(1e6, -.01 + .2j, 50),
            lambda: TransmissionLine(1e6, .2j, 50 - 2j),
            lambda: TransmissionLine.from_rlgc(1e6, r_ohm_per_m=0, l_h_per_m=0,
                                                g_s_per_m=0, c_f_per_m=1e-12),
            lambda: line.evaluate(complex(math.inf), 10),
            lambda: line.evaluate(50, -1),
            lambda: line.evaluate(25j, 1),
            lambda: TabulatedLine(50, .8, [(2e6, .1), (2e6, .2)]),
            lambda: TabulatedLine(50, 1.1, [(2e6, .1), (3e6, .2)]),
            lambda: TabulatedLine(50, .8, [(2e6, -.1), (3e6, .2)]),
            lambda: OpenWireLine(.002, .003, 2.3, .005, 5.8e7, .0002),
            lambda: OpenWireLine(.002, .001, 2.3, .03, 5.8e7, .0002),
            lambda: OpenWireLine(.002, .003, 2.3, .03, 0, .0002),
            lambda: OpenWireLine.for_impedance(1, conductivity_s_per_m=5.8e7, **MATERIAL),
            lambda: reflection_coefficient(50, -50),
            lambda: swr(-25j - 1, 50),
            lambda: ideal_transformer_impedance(50, 0),
            lambda: terminal_voltage_rms(50, -1),
            lambda: terminal_current_rms(10j, 100),
        )
        for index, call in enumerate(invalid):
            with self.subTest(case=index), self.assertRaises(ValueError):
                call()


def rows(relative):
    with (EXAMPLES / relative).open(newline="") as source:
        return list(csv.DictReader(source))


class ArchivedCircuits(unittest.TestCase):
    def close(self, actual, expected):
        self.assertTrue(math.isclose(actual, float(expected), rel_tol=2e-10, abs_tol=1e-10),
                        f"{actual} vs {expected}")

    def test_nine_band_commercial_windowline(self):
        # Historical dry DXE-LL300 table in MHz and dB per 100 ft.
        attenuation = [(1, .240), (2, .320), (4, .415), (6, .437), (8, .459), (10, .485),
                       (14, .515), (18, .646), (22, .568), (26, .625), (30, .668)]
        cable = TabulatedLine(275, .88, tuple((f * 1e6, db / 30.48) for f, db in attenuation))
        data = rows("doublet-100ft-twinlead/results.csv")
        self.assertEqual(len(data), 9)
        for row in data:
            with self.subTest(band=row["band"]):
                load = complex(float(row["R"]), float(row["X"]))
                line = cable.at_frequency(float(row["f_MHz"]) * 1e6)
                result = line.evaluate(load, LENGTH_M)
                self.close(result.input_impedance_ohm.real, row["Rbal"])
                self.close(result.input_impedance_ohm.imag, row["Xbal"])
                self.close(result.matched_attenuation_db, row["matched"])
                self.close(result.dissipative_loss_db, row["loss"])
                self.close(100 * result.delivered_fraction, row["delivered_pct"])
                self.close(swr(load, 275), row["SWR"])
                self.close(line.velocity_factor, .88)

    def test_nine_band_open_wire_both_conductivities(self):
        data = rows("doublet-100ft-openwire-450/results.csv")
        self.assertEqual(len(data), 9)
        for fraction, suffix in ((1, ""), (.4, "_40pct")):
            cable = OpenWireLine.for_impedance(450, conductivity_s_per_m=fraction * 5.8e7, **MATERIAL)
            for row in data:
                with self.subTest(band=row["band"], fraction=fraction):
                    load = complex(float(row["R"]), float(row["X"]))
                    frequency = float(row["f_MHz"]) * 1e6
                    r, _, g, _ = cable.rlgc(frequency)
                    line = cable.at_frequency(frequency)
                    result = line.evaluate(load, LENGTH_M)
                    values = dict(Rbal=result.input_impedance_ohm.real, Xbal=result.input_impedance_ohm.imag,
                                  matched=result.matched_attenuation_db, loss=result.dissipative_loss_db,
                                  delivered_pct=100 * result.delivered_fraction, R_ohm_m=r, G_S_m=g,
                                  VF=line.velocity_factor, Zc_R=line.characteristic_impedance_ohm.real,
                                  Zc_X=line.characteristic_impedance_ohm.imag)
                    for field, value in values.items():
                        self.close(value, row[field + suffix])

    def test_system_optimization_configurations(self):
        configs = {row["label"]: row for row in
                   rows("doublet-system-optimization/final-configurations.csv")}
        data = rows("doublet-system-optimization/final-bands.csv")
        self.assertEqual({float(row["ratio"]) for row in data}, {1, 4})
        self.assertGreater(len({row["Z0"] for row in data}), 1)
        for row in data:
            with self.subTest(label=row["label"], band=row["band"]):
                cable = OpenWireLine.for_impedance(float(row["Z0"]), **MATERIAL,
                                                  conductivity_s_per_m=5.8e7 * float(row["conductivity"]))
                line = cable.at_frequency(float(row["f_MHz"]) * 1e6)
                load = complex(float(row["R_ant"]), float(row["X_ant"]))
                result = line.evaluate(load, LENGTH_M)
                tuner_z = ideal_transformer_impedance(result.input_impedance_ohm, float(row["ratio"]))
                values = dict(R_bal=result.input_impedance_ohm.real, X_bal=result.input_impedance_ohm.imag,
                              R_tuner=tuner_z.real, X_tuner=tuner_z.imag, loss=result.dissipative_loss_db,
                              delivered_pct=100 * result.delivered_fraction, SWR50=swr(tuner_z, 50),
                              V100=terminal_voltage_rms(tuner_z, 100),
                              I100=terminal_current_rms(tuner_z, 100))
                for field, value in values.items():
                    self.close(value, row[field])
                self.close(cable.lossless_velocity_factor, configs[row["label"]]["VF"])
                self.close(cable.spacing_m / .0254, configs[row["label"]]["spacing_in"])
