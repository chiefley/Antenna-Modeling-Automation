"""Quasi-TEM approximation for an isolated, jacketed round-wire pair."""

from dataclasses import dataclass
from functools import cached_property
import math

from .line import C_M_PER_S, TransmissionLine
from .rf import _nonnegative, _positive


# Constants used in the archived experiments.
_MU0 = 4e-7 * math.pi
_EPS0 = 1 / (_MU0 * C_M_PER_S ** 2)
_IMPEDANCE_SCALE = math.sqrt(_MU0 / _EPS0) / math.pi


def _jacket_geometry(conductor_radius_m, jacket_radius_m, relative_permittivity):
    _positive(conductor_radius_m, "Conductor radius")
    _positive(jacket_radius_m, "Jacket radius")
    if jacket_radius_m < conductor_radius_m:
        raise ValueError("Jacket radius must be at least the conductor radius")
    if not math.isfinite(relative_permittivity) or relative_permittivity < 1:
        raise ValueError("Relative permittivity must be finite and at least 1")
    log_ratio = math.log(jacket_radius_m / conductor_radius_m)
    return (1 - 1 / relative_permittivity) * log_ratio, log_ratio / relative_permittivity


@dataclass(frozen=True)
class OpenWireLine:
    """Balanced line with homogeneous effective conductors and loss in the jacket."""

    conductor_radius_m: float
    jacket_radius_m: float
    relative_permittivity: float
    spacing_m: float
    conductivity_s_per_m: float
    loss_tangent: float

    @classmethod
    def for_impedance(cls, nominal_impedance_ohm, *, conductor_radius_m, jacket_radius_m,
                      relative_permittivity, conductivity_s_per_m, loss_tangent):
        """Solve for spacing at the specified nominal lossless impedance."""
        _positive(nominal_impedance_ohm, "Nominal impedance")
        correction, _ = _jacket_geometry(conductor_radius_m, jacket_radius_m, relative_permittivity)
        scaled = nominal_impedance_ohm / _IMPEDANCE_SCALE
        a = correction / 2 + math.hypot(correction / 2, scaled)
        try:
            spacing = 2 * conductor_radius_m * math.cosh(a)
        except OverflowError as exc:
            raise ValueError("Nominal impedance requires an unrepresentable spacing") from exc
        return cls(conductor_radius_m, jacket_radius_m, relative_permittivity, spacing,
                   conductivity_s_per_m, loss_tangent)

    def __post_init__(self):
        correction, electric_jacket = _jacket_geometry(
            self.conductor_radius_m, self.jacket_radius_m, self.relative_permittivity
        )
        _positive(self.spacing_m, "Center spacing")
        if self.spacing_m <= 2 * self.jacket_radius_m:
            raise ValueError("Spacing must exceed the jacket diameter")
        _positive(self.conductivity_s_per_m, "Effective conductor conductivity")
        _nonnegative(self.loss_tangent, "Loss tangent")
        magnetic = math.acosh(self.spacing_m / (2 * self.conductor_radius_m))
        electric = magnetic - correction
        if electric <= 0 or electric_jacket > electric:
            raise ValueError("Jacket geometry is outside the approximation's physical range")

    @cached_property
    def _coefficients(self):
        correction, jacket = _jacket_geometry(
            self.conductor_radius_m, self.jacket_radius_m, self.relative_permittivity
        )
        magnetic = math.acosh(self.spacing_m / (2 * self.conductor_radius_m))
        return magnetic, magnetic - correction, jacket

    @property
    def external_inductance_h_per_m(self):
        return _MU0 * self._coefficients[0] / math.pi

    @property
    def capacitance_f_per_m(self):
        return math.pi * _EPS0 / self._coefficients[1]

    @property
    def dielectric_energy_fraction(self):
        return self._coefficients[2] / self._coefficients[1]

    @property
    def nominal_impedance_ohm(self):
        return math.sqrt(self.external_inductance_h_per_m / self.capacitance_f_per_m)

    @property
    def lossless_velocity_factor(self):
        return 1 / (C_M_PER_S * math.sqrt(self.external_inductance_h_per_m *
                                         self.capacitance_f_per_m))

    def rlgc(self, frequency_hz):
        """Return (R, L, G, C) per meter, including the skin-effect inductance."""
        _positive(frequency_hz, "Frequency")
        omega = math.tau * frequency_hz
        surface_resistance = math.sqrt(math.pi * frequency_hz * _MU0 / self.conductivity_s_per_m)
        resistance = surface_resistance / (math.pi * self.conductor_radius_m)
        inductance = self.external_inductance_h_per_m + resistance / omega
        capacitance = self.capacitance_f_per_m
        conductance = omega * capacitance * self.loss_tangent * self.dielectric_energy_fraction
        return resistance, inductance, conductance, capacitance

    def at_frequency(self, frequency_hz):
        r, l, g, c = self.rlgc(frequency_hz)
        return TransmissionLine.from_rlgc(frequency_hz, r_ohm_per_m=r, l_h_per_m=l,
                                          g_s_per_m=g, c_f_per_m=c)
