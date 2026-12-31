"""Build resolved numerical NEC decks for straight-wire antennas."""

from dataclasses import dataclass, field
import math
from pathlib import Path


def feet(value):
    return value * 0.3048


def inches(value):
    return value * 0.0254


def mhz(value):
    """Convert MHz to Hz."""
    return value * 1e6


def _positive(value, name):
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be positive and finite")


def _count(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _point(point):
    point = tuple(point)
    if len(point) != 3 or not all(map(math.isfinite, point)):
        raise ValueError("A point must contain three finite coordinates in meters")
    return point


def segments_for(length_m, max_segment_m, *, odd=False):
    """Smallest count meeting a length limit, optionally odd."""
    _positive(length_m, "Wire length")
    _positive(max_segment_m, "Maximum segment length")
    count = max(1, math.ceil(length_m / max_segment_m))
    return count + 1 if odd and count % 2 == 0 else count


def reflect(point, *, axis, coordinate_m=0):
    """Reflect a point across a plane perpendicular to X, Y, or Z."""
    if axis not in ("x", "y", "z") or not math.isfinite(coordinate_m):
        raise ValueError("Specify axis x, y or z and a finite plane coordinate")
    point = list(_point(point))
    index = "xyz".index(axis)
    point[index] = 2 * coordinate_m - point[index]
    return _point(point)


@dataclass(frozen=True)
class Segment:
    """One-based segment relative to a wire tag."""
    tag: int
    number: int

    def __post_init__(self):
        _count(self.tag, "Wire tag")
        _count(self.number, "Relative segment")


@dataclass(frozen=True)
class Wire:
    tag: int
    start: tuple[float, float, float]
    end: tuple[float, float, float]
    radius_m: float
    segments: int

    def __post_init__(self):
        _count(self.tag, "Wire tag")
        _count(self.segments, "Segment count")
        object.__setattr__(self, "start", _point(self.start))
        object.__setattr__(self, "end", _point(self.end))
        _positive(math.dist(self.start, self.end), "Wire length")
        _positive(self.radius_m, "Wire radius")

    def segment(self, number):
        segment = Segment(self.tag, number)
        if number > self.segments:
            raise ValueError(f"Segment {number} exceeds wire {self.tag} segment count")
        return segment

    def center(self):
        if self.segments % 2 == 0:
            raise ValueError("A center segment requires an odd segment count")
        return self.segment((self.segments + 1) // 2)


@dataclass
class Geometry:
    wires: list[Wire] = field(default_factory=list)

    def add_wire(self, start, end, *, radius_m, segments, tag=None):
        tags = {wire.tag for wire in self.wires}
        wire = Wire(max(tags, default=0) + 1 if tag is None else tag,
                    start, end, radius_m, segments)
        if wire.tag in tags:
            raise ValueError(f"Duplicate wire tag {wire.tag}")
        self.wires.append(wire)
        return wire

    def add_path(self, points, *, radius_m, segments):
        """Add connected straight wires, with one count or a count per edge."""
        points = tuple(map(_point, points))
        if len(points) < 2:
            raise ValueError("A path needs two or more points")
        counts = (segments,) * (len(points) - 1) if isinstance(segments, int) else tuple(segments)
        if len(counts) != len(points) - 1:
            raise ValueError("Supply one segment count per path edge")
        first = max((wire.tag for wire in self.wires), default=0) + 1
        wires = tuple(Wire(first + index, points[index], points[index + 1], radius_m, count)
                      for index, count in enumerate(counts))
        self.wires.extend(wires)
        return wires

    def global_segment(self, segment):
        """Map a tag-relative segment to its one-based solver index in GW order."""
        offset = 0
        for wire in self.wires:
            if wire.tag == segment.tag:
                return offset + wire.segment(segment.number).number
            offset += wire.segments
        raise ValueError(f"Unknown wire tag {segment.tag}")


@dataclass(frozen=True)
class VoltageSource:
    location: Segment
    voltage_v: complex = 1 + 0j


@dataclass(frozen=True)
class Load:
    """An LD load. A zero range applies to the entire wire."""
    tag: int
    first: int
    last: int
    kind: int
    values: tuple[float, ...]

    @classmethod
    def series_rlc(cls, location, *, resistance_ohm=0, inductance_h=0, capacitance_f=0):
        return cls(location.tag, location.number, location.number, 0,
                   (resistance_ohm, inductance_h, capacitance_f))

    @classmethod
    def series_impedance(cls, location, impedance_ohm):
        return cls(location.tag, location.number, location.number, 4,
                   (impedance_ohm.real, impedance_ohm.imag))

    @classmethod
    def distributed_inductance(cls, wire, henry_per_m, *, first=0, last=0):
        return cls(wire.tag, first, last, 2, (0, henry_per_m, 0))

    @classmethod
    def conductivity(cls, wire, siemens_per_m):
        return cls(wire.tag, 0, 0, 5, (siemens_per_m,))


@dataclass(frozen=True)
class Insulation:
    radius_m: float
    inductance_h_per_m: float


def insulated_wire(conductor_radius_m, jacket_radius_m, relative_permittivity):
    """Return the effective radius and series inductance for a lossless jacket."""
    _positive(conductor_radius_m, "Conductor radius")
    _positive(jacket_radius_m, "Jacket radius")
    if jacket_radius_m < conductor_radius_m:
        raise ValueError("Jacket radius must be at least the conductor radius")
    if not math.isfinite(relative_permittivity) or relative_permittivity < 1:
        raise ValueError("Relative permittivity must be finite and at least one")
    log_ratio = (1 - 1 / relative_permittivity) * math.log(jacket_radius_m / conductor_radius_m)
    return Insulation(conductor_radius_m * math.exp(log_ratio), 2e-7 * log_ratio)


@dataclass(frozen=True)
class Ground:
    """Sommerfeld finite ground, defaulting to the project Pastoral preset."""
    relative_permittivity: float = 17
    conductivity_s_per_m: float = 0.007

    def __post_init__(self):
        if not math.isfinite(self.relative_permittivity) or self.relative_permittivity < 1:
            raise ValueError("Ground relative permittivity must be finite and at least one")
        if not math.isfinite(self.conductivity_s_per_m) or self.conductivity_s_per_m < 0:
            raise ValueError("Ground conductivity must be finite and nonnegative")


@dataclass(frozen=True)
class Sweep:
    start_hz: float
    count: int
    step_hz: float

    def __post_init__(self):
        _positive(self.start_hz, "Starting frequency")
        _count(self.count, "Frequency count")
        _positive(self.step_hz, "Frequency step")
        _positive(self.start_hz + (self.count - 1) * self.step_hz, "Final frequency")

    def frequencies(self):
        return tuple(self.start_hz + index * self.step_hz for index in range(self.count))


def _bounded(value, lower, upper, label):
    if not lower <= value <= upper:
        raise ValueError(f"{label} must be between {lower} and {upper} degrees")


def nec_angles(azimuth_deg, elevation_deg):
    """Convert compass azimuth and elevation to NEC theta and phi."""
    if not math.isfinite(azimuth_deg):
        raise ValueError("Azimuth must be finite")
    _bounded(elevation_deg, -90, 90, "Elevation")
    return 90 - elevation_deg, (90 - azimuth_deg) % 360


def compass_angles(theta_deg, phi_deg):
    """Convert NEC theta and phi to compass azimuth and elevation."""
    _bounded(theta_deg, 0, 180, "Theta")
    if not math.isfinite(phi_deg):
        raise ValueError("Phi must be finite")
    return (90 - phi_deg) % 360, 90 - theta_deg


@dataclass(frozen=True)
class PatternGrid:
    theta_deg: float
    phi_deg: float
    theta_count: int = 1
    phi_count: int = 1
    theta_step_deg: float = 0
    phi_step_deg: float = 0
    range_m: float = 0

    @classmethod
    def direction(cls, azimuth_deg, elevation_deg, *, range_m=0):
        return cls(*nec_angles(azimuth_deg, elevation_deg), range_m=range_m)

    def __post_init__(self):
        for start, count, step, upper, label in (
            (self.theta_deg, self.theta_count, self.theta_step_deg, 180, "Theta"),
            (self.phi_deg, self.phi_count, self.phi_step_deg, 360, "Phi"),
        ):
            _count(count, f"{label} sample count")
            if not math.isfinite(step) or (count > 1 and abs(step) < 0.01):
                raise ValueError(f"{label} step must resolve distinct printed angles")
            _bounded(start, 0, upper, label)
            _bounded(round(start + (count - 1) * step, 10), 0, upper, label)
            if any(not math.isclose(angle, round(angle, 2), rel_tol=0, abs_tol=1e-10)
                   for angle in (start, step)):
                raise ValueError(f"{label} grid requires 0.01 degree precision")
        if not math.isfinite(self.range_m) or self.range_m < 0:
            raise ValueError("Far-field range must be finite and nonnegative")


@dataclass(frozen=True)
class Output:
    segment_currents: bool = False
    patterns: tuple[PatternGrid, ...] = ()


def _card(*values):
    return " ".join(format(value or 0, ".15g") if isinstance(value, float) else str(value)
                    for value in values)


@dataclass
class Model:
    geometry: Geometry
    sources: tuple[VoltageSource, ...]
    frequency_hz: float | Sweep | tuple[float, ...]
    loads: tuple[Load, ...] = ()
    ground: Ground | None = field(default_factory=Ground)
    output: Output = field(default_factory=Output)
    description: str = "Numerical wire antenna"

    def frequencies_hz(self):
        spec = self.frequency_hz
        if isinstance(spec, Sweep):
            return spec.frequencies()
        return (spec,) if isinstance(spec, (int, float)) else tuple(spec)

    def deck(self):
        """Validate the model and return a deterministic ASCII NEC deck."""
        wires = {wire.tag: wire for wire in self.geometry.wires}
        if not wires or len(wires) != len(self.geometry.wires):
            raise ValueError("Geometry requires one or more uniquely tagged wires")
        frequencies = self.frequencies_hz()
        if not frequencies:
            raise ValueError("Specify at least one frequency")
        for frequency in frequencies:
            _positive(frequency, "Frequency")
        if not self.sources:
            raise ValueError("Specify at least one voltage source")
        if len({source.location for source in self.sources}) != len(self.sources):
            raise ValueError("Duplicate voltage source segment")

        description = self.description.encode("ascii", errors="replace").decode("ascii")
        lines = [f"CM {line}" for line in description.splitlines()]
        lines.extend(("CM SI geometry: x east, y north, z up; FR in MHz", "CE"))
        for wire in wires.values():
            lines.append(_card("GW", wire.tag, wire.segments, *wire.start, *wire.end, wire.radius_m))
        lines.append("GE 0" if self.ground is None else "GE 1")
        if self.ground is not None:
            lines.append(_card("GN", 2, 0, 0, 0, self.ground.relative_permittivity,
                               self.ground.conductivity_s_per_m))

        for load in self.loads:
            self._validate_load(load, wires)
            lines.append(_card("LD", load.kind, load.tag, load.first, load.last, *load.values))
        for source in self.sources:
            self.geometry.global_segment(source.location)
            voltage = complex(source.voltage_v)
            if not (math.isfinite(voltage.real) and math.isfinite(voltage.imag) and voltage):
                raise ValueError("Source voltage must be finite and nonzero")
            lines.append(_card("EX", 0, source.location.tag, source.location.number, 0,
                               voltage.real, voltage.imag))
        if not self.output.segment_currents:
            lines.append("PT -1")
        actions = [_card("RP", 0, grid.theta_count, grid.phi_count, 1000,
                         round(grid.theta_deg, 2), round(grid.phi_deg, 2),
                         round(grid.theta_step_deg, 2), round(grid.phi_step_deg, 2),
                         grid.range_m) for grid in self.output.patterns] or ["XQ"]

        if isinstance(self.frequency_hz, Sweep) and len(actions) == 1:
            sweep = self.frequency_hz
            lines.append(_card("FR", 0, sweep.count, 0, 0, sweep.start_hz / 1e6, sweep.step_hz / 1e6))
            lines.extend(actions)
        else:
            for frequency in frequencies:
                lines.append(_card("FR", 0, 1, 0, 0, frequency / 1e6, 0))
                lines.extend(actions)
        return "\n".join([*lines, "EN", ""])

    @staticmethod
    def _validate_load(load, wires):
        if load.tag not in wires:
            raise ValueError(f"Unknown load wire tag {load.tag}")
        if (load.first, load.last) != (0, 0):
            if (type(load.first) is not int or type(load.last) is not int or
                    not 1 <= load.first <= load.last <= wires[load.tag].segments):
                raise ValueError(f"Invalid load range on wire {load.tag}")
        sizes = {0: 3, 2: 3, 4: 2, 5: 1}
        if load.kind not in sizes or len(load.values) != sizes[load.kind]:
            raise ValueError("Unsupported load specification")
        if not all(map(math.isfinite, load.values)):
            raise ValueError("Load values must be finite")
        if load.kind != 4 and any(value < 0 for value in load.values):
            raise ValueError("RLC and conductivity values must be nonnegative")
        if load.kind == 5:
            _positive(load.values[0], "Wire conductivity")

    def write(self, path):
        """Write a numerical deck and return its Path for use with nec.run()."""
        path = Path(path)
        path.write_text(self.deck(), encoding="ascii")
        return path
