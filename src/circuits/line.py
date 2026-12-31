"""Uniform transmission lines parameterized at a single frequency."""

from bisect import bisect_left
from dataclasses import dataclass
import cmath
import math

from .rf import _finite_impedance, _nonnegative, _positive


C_M_PER_S = 299_792_458
_DB_PER_NEPER = 20 / math.log(10)


@dataclass(frozen=True)
class LineResult:
    input_impedance_ohm: complex
    matched_attenuation_db: float
    dissipative_loss_db: float
    delivered_fraction: float


@dataclass(frozen=True)
class TransmissionLine:
    """Forward-wave propagation using exp(-gamma*x) and the exp(j omega t) convention."""

    frequency_hz: float
    gamma_per_m: complex
    characteristic_impedance_ohm: complex

    def __post_init__(self):
        _positive(self.frequency_hz, "Frequency")
        gamma = complex(self.gamma_per_m)
        impedance = _finite_impedance(self.characteristic_impedance_ohm)
        _positive(impedance.real, "Characteristic impedance resistance")
        _nonnegative(gamma.real, "Attenuation constant")
        _nonnegative(gamma.imag, "Phase constant")
        # Series impedance and shunt admittance must describe passive distributed loss.
        for parameter in (gamma * impedance, gamma / impedance):
            if parameter.real < -1e-12 * abs(parameter):
                raise ValueError("Propagation constant and characteristic impedance imply an active line")

    @classmethod
    def from_rlgc(cls, frequency_hz, *, r_ohm_per_m, l_h_per_m, g_s_per_m, c_f_per_m):
        """Build a line from per-meter RLGC evaluated at frequency_hz."""
        _positive(frequency_hz, "Frequency")
        _nonnegative(r_ohm_per_m, "Series resistance")
        _positive(l_h_per_m, "Series inductance")
        _nonnegative(g_s_per_m, "Shunt conductance")
        _positive(c_f_per_m, "Shunt capacitance")
        omega = math.tau * frequency_hz
        series = complex(r_ohm_per_m, omega * l_h_per_m)
        shunt = complex(g_s_per_m, omega * c_f_per_m)
        return cls(frequency_hz, cmath.sqrt(series * shunt), cmath.sqrt(series / shunt))

    @property
    def phase_velocity_m_per_s(self):
        _positive(self.gamma_per_m.imag, "Phase constant")
        return math.tau * self.frequency_hz / self.gamma_per_m.imag

    @property
    def velocity_factor(self):
        return self.phase_velocity_m_per_s / C_M_PER_S

    def matched_attenuation_db(self, length_m):
        _nonnegative(length_m, "Line length")
        return _DB_PER_NEPER * self.gamma_per_m.real * length_m

    def _scaled_input(self, load, length_m):
        # ABCD voltage and current for 1 A at the load, scaled by exp(-gamma*length).
        # The remaining exponential decays and cannot overflow for a passive line.
        distance = self.gamma_per_m * length_m
        backward = cmath.exp(-2 * distance)
        a = (1 + backward) / 2
        b = (1 - backward) / 2
        zc = self.characteristic_impedance_ohm
        return a * load + zc * b, b * load / zc + a

    def input_impedance(self, load_ohm, length_m):
        """Transform a finite passive load, including a short or a reactive load."""
        load = _finite_impedance(load_ohm)
        _nonnegative(length_m, "Line length")
        if not length_m:
            return load
        voltage, current = self._scaled_input(load, length_m)
        if not current:
            return complex(math.inf)
        return voltage / current

    def evaluate(self, load_ohm, length_m):
        """Return impedance and real-power ratios for a load with positive resistance."""
        load = _finite_impedance(load_ohm)
        _positive(load.real, "Load resistance for power calculations")
        matched = self.matched_attenuation_db(length_m)
        if not length_m:
            return LineResult(load, 0.0, 0.0, 1.0)

        voltage, current = self._scaled_input(load, length_m)
        accepted_scaled_w = (voltage * current.conjugate()).real
        _positive(accepted_scaled_w, "Scaled accepted power")
        # Undo the exponential scaling in dB before calculating the delivered fraction.
        loss = matched + 10 * (math.log10(accepted_scaled_w) - math.log10(load.real))
        if loss < -1e-8:
            raise ValueError("Calculated input power is below delivered power")
        loss = max(0.0, loss)
        return LineResult(voltage / current, matched, loss, 10 ** (-loss / 10))


@dataclass(frozen=True)
class TabulatedLine:
    """Real nominal impedance and (Hz, matched attenuation in dB/m) data."""

    nominal_impedance_ohm: float
    velocity_factor: float
    attenuation_table: tuple[tuple[float, float], ...]

    def __post_init__(self):
        _positive(self.nominal_impedance_ohm, "Nominal impedance")
        _positive(self.velocity_factor, "Velocity factor")
        if self.velocity_factor > 1:
            raise ValueError("Tabulated line velocity factor cannot exceed 1")
        table = tuple(tuple(row) for row in self.attenuation_table)
        if len(table) < 2:
            raise ValueError("Supply at least two attenuation points")
        previous = 0
        for frequency, attenuation in table:
            _positive(frequency, "Tabulated frequency")
            _nonnegative(attenuation, "Matched attenuation")
            if frequency <= previous:
                raise ValueError("Tabulated frequencies must be strictly increasing")
            previous = frequency
        object.__setattr__(self, "attenuation_table", table)

    def at_frequency(self, frequency_hz):
        _positive(frequency_hz, "Frequency")
        table = self.attenuation_table
        if not table[0][0] <= frequency_hz <= table[-1][0]:
            raise ValueError("Frequency is outside the attenuation table")
        upper = bisect_left(table, frequency_hz, key=lambda row: row[0])
        high_hz, high_db = table[upper]
        attenuation = high_db
        if frequency_hz != high_hz:
            low_hz, low_db = table[upper - 1]
            fraction = (frequency_hz - low_hz) / (high_hz - low_hz)
            attenuation = low_db + fraction * (high_db - low_db)
        beta = math.tau * frequency_hz / (C_M_PER_S * self.velocity_factor)
        return TransmissionLine(frequency_hz, complex(attenuation / _DB_PER_NEPER, beta),
                                complex(self.nominal_impedance_ohm))
