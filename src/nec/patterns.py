"""Numerical analysis of NEC Pattern and PatternSample data."""

from dataclasses import dataclass
import math

from .model import compass_angles, nec_angles
from .report import PatternSample


class PatternError(ValueError):
    """Required pattern data are missing, ambiguous, or incompatible."""


_FREE_SPACE_IMPEDANCE_OHM = 376.730313668
_ANGLE_DIGITS = 10


def _phi_key(phi_deg):
    return round(phi_deg % 360, _ANGLE_DIGITS) % 360


def _key(theta_deg, phi_deg):
    # Reuse validation and allow only arithmetic roundoff in angular matching.
    compass_angles(theta_deg, phi_deg)
    return round(theta_deg, _ANGLE_DIGITS), _phi_key(phi_deg)


def _index(pattern):
    points = {}
    raw_angles = set()
    for sample in pattern.samples:
        theta, phi = _key(sample.theta_deg, sample.phi_deg)
        angles = (theta, phi)
        raw = (theta, round(sample.phi_deg, _ANGLE_DIGITS))
        if len(sample.gain_db) != 3 or not all(map(math.isfinite, sample.gain_db)):
            raise PatternError(f"Invalid gain at NEC angles {angles}")
        if raw in raw_angles:
            raise PatternError(f"Duplicate NEC angles {raw}")
        raw_angles.add(raw)
        if angles in points:
            if points[angles].gain_db != sample.gain_db:
                raise PatternError(f"Inconsistent gains at equivalent NEC angles {angles}")
        else:
            points[angles] = sample
    return points


def _find(points, theta_deg, phi_deg):
    key = _key(theta_deg, phi_deg)
    try:
        return points[key]
    except KeyError:
        raise PatternError(f"No sample at NEC theta={theta_deg:g}, phi={phi_deg:g} degrees") from None


def sample_at_nec(pattern, theta_deg, phi_deg):
    """Return the original sample at the specified NEC angles."""
    return _find(_index(pattern), theta_deg, phi_deg)


def sample_at(pattern, azimuth_deg, elevation_deg):
    """Return the original sample at the specified compass direction."""
    return sample_at_nec(pattern, *nec_angles(azimuth_deg, elevation_deg))


def samples_at(pattern, directions):
    """Return original samples for (compass azimuth, elevation) pairs in input order."""
    points = _index(pattern)
    return tuple(_find(points, *nec_angles(*direction)) for direction in directions)


def azimuth_cut(pattern, elevation_deg):
    """Available samples at a specified elevation, sorted by compass azimuth."""
    theta, _ = _key(*nec_angles(0, elevation_deg))
    result = [sample for (t, _), sample in _index(pattern).items() if t == theta]
    if not result:
        raise PatternError(f"No azimuth cut at elevation {elevation_deg:g} degrees")
    return tuple(sorted(result, key=lambda sample: compass_angles(sample.theta_deg, sample.phi_deg)[0]))


def elevation_cut(pattern, azimuth_deg):
    """Available samples on a specified compass bearing, sorted by elevation."""
    _, phi = _key(*nec_angles(azimuth_deg, 0))
    result = [sample for (_, p), sample in _index(pattern).items() if p == phi]
    if not result:
        raise PatternError(f"No elevation cut at azimuth {azimuth_deg:g} degrees")
    return tuple(sorted(result, key=lambda sample: -sample.theta_deg))


@dataclass(frozen=True)
class AngularRegion:
    """Inclusive compass bounds, following increasing azimuth through north if needed."""

    elevation_deg: tuple[float, float] = (-90, 90)
    azimuth_deg: tuple[float, float] | None = None

    def __post_init__(self):
        low, high = self.elevation_deg
        nec_angles(0, low)
        nec_angles(0, high)
        if low > high:
            raise PatternError("Elevation bounds must be in increasing order")
        if self.azimuth_deg is not None:
            start, end = self.azimuth_deg
            if not all(math.isfinite(value) for value in (start, end)) or abs(end - start) > 360:
                raise PatternError("Azimuth bounds must be finite and span at most one revolution")

    def contains_nec(self, theta_deg, phi_deg):
        azimuth, elevation = compass_angles(theta_deg, phi_deg)
        low, high = self.elevation_deg
        if not round(low, _ANGLE_DIGITS) <= round(elevation, _ANGLE_DIGITS) <= round(high, _ANGLE_DIGITS):
            return False
        if self.azimuth_deg is None:
            return True
        start, end = self.azimuth_deg
        if abs(end - start) == 360:
            return True
        return _phi_key(azimuth - start) <= _phi_key(end - start)


def _select(points, region):
    if region is None:
        return points
    return {angles: sample for angles, sample in points.items() if region.contains_nec(*angles)}


def select_samples(pattern, region):
    """Return samples in the region, in original report order."""
    return tuple(_select(_index(pattern), region).values())


def total_gain_db(pattern, azimuth_deg, elevation_deg):
    """Return the reported total for the pattern's own gain definition."""
    return sample_at(pattern, azimuth_deg, elevation_deg).gain_db[2]


def directional_difference_db(pattern, first, second):
    """Subtract the gain in the second compass direction from the first."""
    a, b = samples_at(pattern, (first, second))
    return a.gain_db[2] - b.gain_db[2]


def front_to_back_db(pattern, forward, rearward):
    """Forward minus rearward total gain for two explicitly chosen directions."""
    return directional_difference_db(pattern, forward, rearward)


def _field_power(sample):
    power = abs(sample.e_theta) ** 2 + abs(sample.e_phi) ** 2
    if not math.isfinite(power):
        raise PatternError("Nonfinite electric field magnitude")
    return power


def sampled_peak(pattern, *, region=None, field_tiebreak=False):
    """Return the highest printed total; ties use fields if requested, then report order."""
    points = _select(_index(pattern), region)
    if not points:
        raise PatternError("No samples available for a peak")
    best_gain = max(sample.gain_db[2] for sample in points.values())
    tied = (sample for sample in points.values() if sample.gain_db[2] == best_gain)
    return max(tied, key=_field_power) if field_tiebreak else next(tied)


def _require_power(pattern):
    if pattern.gain_kind != "power":
        raise PatternError("Accepted-power gain data are required")


def field_gain_dbi(pattern, sample, accepted_power_w):
    """Compute accepted-power gain from a sample's peak NEC far-zone fields."""
    _require_power(pattern)
    if not math.isfinite(accepted_power_w) or accepted_power_w <= 0:
        raise PatternError("Accepted power must be positive and finite")
    distance = 1 if pattern.range_m is None else pattern.range_m
    if not math.isfinite(distance) or distance <= 0:
        raise PatternError("Explicit far-field range must be positive and finite")
    power = _field_power(sample)
    if power == 0:
        return -math.inf
    return (10 * (math.log10(power) - math.log10(accepted_power_w)
                  + math.log10(2 * math.pi / _FREE_SPACE_IMPEDANCE_OHM))
            + 20 * math.log10(distance))


def _compatible(pattern, reference):
    if pattern.gain_kind not in ("power", "directivity") or pattern.gain_kind != reference.gain_kind:
        raise PatternError("Patterns must use the same known gain definition")


def gain_improvement_db(pattern, reference, azimuth_deg, elevation_deg):
    """Subtract reference total gain from candidate total gain at a compass direction."""
    _compatible(pattern, reference)
    return (total_gain_db(pattern, azimuth_deg, elevation_deg)
            - total_gain_db(reference, azimuth_deg, elevation_deg))


@dataclass(frozen=True)
class GainDifference:
    reference: PatternSample
    candidate: PatternSample

    @property
    def delta_db(self):
        return self.candidate.gain_db[2] - self.reference.gain_db[2]


def _reflect(theta, phi, axis):
    if axis == "x":
        return _key(theta, 180 - phi)
    if axis == "y":
        return _key(theta, -phi)
    if axis == "z":
        return _key(180 - theta, phi)
    return theta, phi


def compare_patterns(pattern, reference, *, region=None, reference_floor_db=None, mirror_axis=None):
    """Pair candidate and reference by angle, optionally reflecting candidate directions."""
    _compatible(pattern, reference)
    if mirror_axis not in (None, "x", "y", "z"):
        raise PatternError("Mirror axis must be x, y or z")
    if reference_floor_db is not None and not math.isfinite(reference_floor_db):
        raise PatternError("Reference floor must be finite")
    originals = _select(_index(reference), region)
    reflected = {_reflect(*angles, mirror_axis): sample for angles, sample in _index(pattern).items()}
    candidates = _select(reflected, region)
    if candidates.keys() != originals.keys():
        raise PatternError("Patterns have incompatible angular samples in the comparison region")
    pairs = tuple(GainDifference(sample, candidates[angles]) for angles, sample in originals.items()
                  if reference_floor_db is None or sample.gain_db[2] >= reference_floor_db)
    if not pairs:
        raise PatternError("No samples remain for comparison")
    return pairs


def maximum_gain_difference(differences):
    """Return the first pair with the greatest absolute total gain difference."""
    result = max(differences, key=lambda pair: abs(pair.delta_db), default=None)
    if result is None:
        raise PatternError("No differences available")
    return result


def upper_hemisphere_fraction(pattern):
    """Integrate upper-hemisphere accepted-power gain using a complete regular grid."""
    _require_power(pattern)
    points = {(theta, phi): sample for (theta, phi), sample in _index(pattern).items() if theta <= 90}
    thetas = sorted({theta for theta, _ in points})
    phis = sorted({phi for _, phi in points})
    if (len(thetas) < 3 or len(phis) < 4 or thetas[0] != 0 or thetas[-1] != 90
            or len(points) != len(thetas) * len(phis)):
        raise PatternError("Integration requires a complete upper-hemisphere grid")
    theta_step = 90 / (len(thetas) - 1)
    phi_step = 360 / len(phis)
    if (any(not math.isclose(theta, i * theta_step, abs_tol=1e-8, rel_tol=0)
            for i, theta in enumerate(thetas))
            or any(not math.isclose(phi, phis[0] + i * phi_step, abs_tol=1e-8, rel_tol=0)
                   for i, phi in enumerate(phis))):
        raise PatternError("Integration requires regular theta and periodic phi spacing")
    weights = {theta: (0.5 if theta in (0, 90) else 1) * math.sin(math.radians(theta))
               for theta in thetas}
    integral = math.fsum(weights[theta] * 10 ** (sample.gain_db[2] / 10)
                         for (theta, _), sample in points.items())
    return integral * math.radians(theta_step) * math.radians(phi_step) / (4 * math.pi)
