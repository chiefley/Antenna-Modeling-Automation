"""Parse numerical NEC-5 and NEC2DXS reports, including archived reports."""

from collections import Counter
from dataclasses import dataclass, field
import cmath
import math
from pathlib import Path
import re


class ReportError(ValueError):
    """The report is unsupported, incomplete, or numerically inconsistent."""


@dataclass(frozen=True)
class Source:
    tag: int
    segment: int
    voltage_v: complex
    current_a: complex
    impedance_ohm: complex
    admittance_s: complex
    power_w: float
    element_type: int | None


@dataclass(frozen=True)
class WireCurrent:
    segment: int
    tag: int
    center_wavelengths: tuple
    length_wavelengths: float
    current_a: complex


@dataclass(frozen=True)
class PatternSample:
    theta_deg: float
    phi_deg: float
    gain_db: tuple
    axial_ratio: float
    tilt_deg: float
    sense: str
    e_theta: complex
    e_phi: complex


@dataclass
class Pattern:
    range_m: float | None = None
    gain_kind: str | None = None
    gain_basis: str | None = None
    average_gain_linear: float | None = None
    samples: list[PatternSample] = field(default_factory=list)


@dataclass
class Calculation:
    frequency_mhz: float
    sources: list[Source] = field(default_factory=list)
    currents: list[WireCurrent] = field(default_factory=list)
    power: dict[str, float] = field(default_factory=dict)
    patterns: list[Pattern] = field(default_factory=list)


@dataclass
class Report:
    engine: str
    calculations: list[Calculation]
    solver_seconds: float


NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EDed][+-]?\d+)?"
CARD = re.compile(r"^\s*\*+ (?:INPUT LINE|DATA CARD NO\.)\s*\d+\s+([A-Z]{2})\s+(.*)")
FAILURE = re.compile(
    r"(?im)^\s*\**\s*(?:error\b|fatal\b|forrtl:|invalid\b|abnormal termination)"
    r"|\b(?:segment data error|singular matrix|execution terminated)\b"
)
POWER = re.compile(
    rf"(INPUT POWER|RADIATED POWER|STRUCTURE LOSS|WIRE LOSS|NETWORK LOSS|"
    rf"SURFACE LOSS|GROUND LOSS|EFFICIENCY)\s*=\s*({NUMBER})"
)


def _number(value):
    number = float(value.upper().replace("D", "E"))
    if not math.isfinite(number):
        raise ReportError(f"Nonfinite number: {value}")
    return number


def _columns(line):
    return [_number(value) for value in re.findall(NUMBER, line)]


def _close(a, b, label, *, relative=0.0005, absolute=1e-10):
    if abs(a - b) > max(absolute, relative * max(abs(a), abs(b))):
        raise ReportError(f"Inconsistent {label}: {a} vs {b}")


def _validate(calculation):
    power = calculation.power
    for source in calculation.sources:
        if source.current_a:
            _close(source.impedance_ohm, source.voltage_v / source.current_a, "V/I")
        _close(source.power_w, (source.voltage_v * source.current_a.conjugate()).real / 2,
               "source power", absolute=1e-9)
    if power:
        required = {"input_power", "radiated_power", "efficiency"}
        if not required <= power.keys() or not any(
            key in power for key in ("wire_loss", "structure_loss")
        ):
            raise ReportError("Incomplete power budget")
        accepted = power["input_power"]
        if calculation.sources:
            _close(accepted, sum(source.power_w for source in calculation.sources),
                   "input power", absolute=1e-9)
        _close(accepted, power["radiated_power"] + sum(
            value for label, value in power.items() if label.endswith("_loss")
        ), "power budget", absolute=1e-9)
        if accepted:
            _close(power["efficiency"], 100 * power["radiated_power"] / accepted,
                   "efficiency", absolute=0.015)
    for rows, label in (([(s.tag, s.segment) for s in calculation.sources], "source"),
                        ([s.segment for s in calculation.currents], "wire segment")):
        if len(rows) != len(set(rows)):
            raise ReportError(f"Duplicate {label} rows")


def _validate_cards(cards, calculations, wire_count):
    """Check output requests in the common voltage-fed FR/XQ/RP/PT workflow."""
    frequencies = None
    expected = []
    targets = []
    sources = 0
    current_mode = -2
    for card, values in cards:
        if card == "FR":
            mode, count = map(int, values[:2])
            start, step = values[4:6]
            frequencies = ([start + index * step if mode == 0 else start * step ** index
                            for index in range(count or 1)] if mode in (0, 1) else None)
            targets = []
        elif card == "EX":
            sources = sources + 1 if values[0] in (0, 5) else 0
            targets = []
        elif card == "PT":
            current_mode = int(values[0])
            if current_mode == 0 and not values[2]:
                current_mode = -2
        elif card in ("GN", "LD", "NT", "TL", "NE", "NH", "NX"):
            # Other calculation sequences may change when NEC reuses cached results.
            if card in ("NE", "NH", "NX"):
                return
            targets = []
        elif card in ("RP", "XQ"):
            fresh = not targets
            if fresh:
                targets = [(frequency, sources, current_mode, []) for frequency in (frequencies or [None])]
                expected.extend(targets)
            if card == "RP" and values[0] == 0:
                nt, np = map(int, values[1:3])
                theta, phi, dt, dp = values[4:8]
                grid = Counter((round(theta + i * dt, 2), round(phi + j * dp, 2))
                               for i in range(nt or 1) for j in range(np or 1))
                average_only = int(values[3]) % 10 == 2
                for target in targets if fresh else targets[-1:]:
                    target[3].append((Counter() if average_only else grid, average_only))
            elif card == "RP" or values[0]:
                return
    if expected and len(expected) != len(calculations):
        raise ReportError(f"Expected {len(expected)} calculations, found {len(calculations)}")
    for (frequency, sources, current_mode, grids), result in zip(expected, calculations):
        if frequency is not None:
            _close(result.frequency_mhz, frequency, "frequency", relative=0.00005)
        if sources and (len(result.sources) != sources or not result.power):
            raise ReportError("Missing source rows or power budget")
        if sources and current_mode != -1 and wire_count and not result.currents:
            raise ReportError("Missing requested wire currents")
        if sources and current_mode == -2 and wire_count is not None and len(result.currents) != wire_count:
            raise ReportError("Incomplete wire current table")
        if len(grids) != len(result.patterns):
            raise ReportError("Missing or extra radiation pattern tables")
        for (grid, average_only), pattern in zip(grids, result.patterns):
            if average_only and pattern.average_gain_linear is None:
                raise ReportError("Missing average power gain")
            angles = Counter((sample.theta_deg, sample.phi_deg) for sample in pattern.samples)
            if angles != grid:
                raise ReportError("Missing, duplicate, or unexpected pattern angles")


def parse_report(path, *, expected_frequencies_mhz=None):
    """Read a completed report. Optional expected frequencies are ordered, in MHz."""
    try:
        return _parse(Path(path).read_text(encoding="ascii", errors="replace"),
                      expected_frequencies_mhz)
    except OSError as exc:
        raise ReportError(f"Cannot read report {path}: {exc}") from exc
    except (OverflowError, IndexError) as exc:
        raise ReportError(f"Invalid numerical report {path}") from exc


def _parse(text, expected_frequencies):
    if FAILURE.search(text):
        raise ReportError(f"Solver diagnostic: {FAILURE.search(text).group().strip()}")
    if "CODE (NEC-5)" in text:
        engine = "nec5"
    elif "NUMERICAL ELECTROMAGNETICS CODE" in text and "DATA CARD NO." in text:
        engine = "nec2dxs"
    else:
        raise ReportError("Unrecognized NEC report header")
    runtime = re.search(rf"(?im)^\s*RUN TIME\s*=\s*({NUMBER})\s*\Z", text)
    if not runtime:
        raise ReportError("Missing final RUN TIME marker")

    wire_counts = re.findall(r"TOTAL SEGMENTS USED\s*=\s*(\d+)|Number of wire elements\s*:\s*(\d+)", text)
    wire_count = int(next(filter(None, wire_counts[0]))) if len(wire_counts) == 1 else None
    calculations = []
    cards = []
    section = None
    for line in text.splitlines():
        match = CARD.match(line)
        if match:
            cards.append((match[1], _columns(match[2])))
            section = None
            continue
        match = re.search(rf"FREQUENCY\s*=\s*({NUMBER})\s*MHZ", line, re.I)
        if match:
            result = Calculation(_number(match[1]))
            calculations.append(result)
            section = None
            continue
        if not calculations:
            continue
        if "ANTENNA INPUT PARAMETERS" in line:
            section = "source"
        elif "CURRENTS AND LOCATION" in line or "Wire Currents" in line:
            section = "current"
        elif "POWER BUDGET" in line:
            section = "power"
        elif "RADIATION PATTERNS" in line:
            section = "pattern"
            pattern = Pattern()
            result.patterns.append(pattern)
        elif section == "power" and (match := POWER.search(line)):
            result.power[match[1].lower().replace(" ", "_")] = _number(match[2])
        elif section == "pattern" and (match := re.match(rf"\s*RANGE\s*=\s*({NUMBER})", line)):
            pattern.range_m = _number(match[1])
        elif section == "pattern" and "POLARIZATION" in line:
            pattern.gain_kind = "directivity" if "DIRECTIV" in line else "power"
        elif section == "pattern" and "AXIAL" in line:
            pattern.gain_basis = "major_minor" if "MAJOR" in line else "vertical_horizontal"
        elif section == "pattern" and (match := re.search(rf"AVERAGE POWER GAIN\s*=\s*({NUMBER})", line)):
            pattern.average_gain_linear = _number(match[1])
        elif section and re.match(r"\s*[+-]?\d", line):
            if section == "source":
                values = _columns(line)
                count = 12 if engine == "nec5" else 11
                if len(values) != count:
                    raise ReportError(f"Malformed source row: {line.strip()}")
                tag, segment = map(int, values[:2])
                element_type = int(values[2]) if engine == "nec5" else None
                vr, vi, ir, ii, zr, zi, yr, yi, watts = values[-9:]
                result.sources.append(Source(tag, segment, complex(vr, vi), complex(ir, ii),
                                             complex(zr, zi), complex(yr, yi), watts, element_type))
            elif section == "current":
                values = _columns(line)
                if len(values) != 10:
                    raise ReportError(f"Malformed wire current row: {line.strip()}")
                result.currents.append(WireCurrent(int(values[0]), int(values[1]), tuple(values[2:5]),
                                                   values[5], complex(*values[6:8])))
            elif section == "pattern":
                values = _columns(line)
                if len(values) != 11:
                    raise ReportError(f"Malformed radiation pattern row: {line.strip()}")
                theta, phi, g1, g2, total, ratio, tilt, em, ep, pm, pp = values
                sense = re.search(r"\b(?:LINEAR|RIGHT|LEFT)\b", line)
                pattern.samples.append(PatternSample(
                    theta, phi, (g1, g2, total), ratio, tilt, sense[0] if sense else "",
                    cmath.rect(em, math.radians(ep)), cmath.rect(pm, math.radians(pp))
                ))

    if not calculations or not cards or cards[-1][0] != "EN":
        raise ReportError("Missing calculation data or EN card")
    for result in calculations:
        _validate(result)
        if not (result.sources or result.currents or result.power or result.patterns):
            raise ReportError(f"No results at {result.frequency_mhz} MHz")
        if any(not pattern.samples and pattern.average_gain_linear is None
               for pattern in result.patterns):
            raise ReportError("Empty radiation pattern table")
    _validate_cards(cards, calculations, wire_count)
    if expected_frequencies is not None:
        expected = list(expected_frequencies)
        if len(expected) != len(calculations):
            raise ReportError("Unexpected number of frequencies")
        for frequency, result in zip(expected, calculations):
            _close(result.frequency_mhz, frequency, "frequency", relative=0.00005)
    return Report(engine, calculations, _number(runtime[1]))

