"""Basic RF terminal calculations using RMS voltage and current."""

import math


def _finite_impedance(value):
    impedance = complex(value)
    if not (math.isfinite(impedance.real) and math.isfinite(impedance.imag)):
        raise ValueError("Impedance must be finite")
    if impedance.real < 0:
        raise ValueError("Impedance must have nonnegative resistance")
    return impedance


def _positive(value, name):
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")


def _nonnegative(value, name):
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative")


def reflection_coefficient(impedance_ohm, reference_ohm):
    """Voltage reflection coefficient relative to a real positive reference."""
    impedance = _finite_impedance(impedance_ohm)
    _positive(reference_ohm, "Reference impedance")
    return (impedance - reference_ohm) / (impedance + reference_ohm)


def swr(impedance_ohm, reference_ohm):
    """Standing-wave ratio for a real reference, infinite for a reactive load."""
    impedance = _finite_impedance(impedance_ohm)
    magnitude = abs(reflection_coefficient(impedance, reference_ohm))
    if not impedance.real:
        return math.inf
    # Algebraic form avoids subtracting two nearly equal values at high SWR.
    return ((1 + magnitude) * abs(impedance + reference_ohm) / 2) ** 2 / (
        impedance.real * reference_ohm
    )


def ideal_transformer_impedance(load_ohm, impedance_ratio):
    """Refer a load to the other port using Z_seen = Z_load / impedance_ratio."""
    load = _finite_impedance(load_ohm)
    _positive(impedance_ratio, "Transformer impedance ratio")
    return load / impedance_ratio


def terminal_current_rms(impedance_ohm, power_w):
    """Current magnitude at a specified net real power."""
    resistance = _finite_impedance(impedance_ohm).real
    _positive(resistance, "Terminal resistance")
    _nonnegative(power_w, "Net real power")
    return math.sqrt(power_w / resistance)


def terminal_voltage_rms(impedance_ohm, power_w):
    """Voltage magnitude at a specified net real power."""
    return abs(impedance_ohm) * terminal_current_rms(impedance_ohm, power_w)
