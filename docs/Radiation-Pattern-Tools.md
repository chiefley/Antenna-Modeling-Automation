# Radiation-pattern analysis

Use `src.nec.patterns` with the `Pattern` objects from `parse_report()` or `run()`. The functions return original `PatternSample` objects or derived quantities. Keep the parent calculation to retain the frequency, input power, and pattern identity. The pattern records gain definition, polarization basis and explicit field range.

## Inspect a radiation pattern

```python
from src.nec import parse_report
from src.nec.model import compass_angles
from src.nec.patterns import (
    azimuth_cut, field_gain_dbi, sample_at, sampled_peak, upper_hemisphere_fraction,
)

calc, = parse_report("examples/reference-dipole/reference/reference.out").calculations
pattern, = calc.patterns
east = sample_at(pattern, azimuth_deg=90, elevation_deg=20)
print(calc.frequency_mhz, east.gain_db[2], field_gain_dbi(pattern, east, calc.power["input_power"]))
print(compass_angles(east.theta_deg, east.phi_deg))
print(len(azimuth_cut(pattern, elevation_deg=20)))
peak = sampled_peak(pattern, field_tiebreak=True)
print(peak.gain_db[2], compass_angles(peak.theta_deg, peak.phi_deg))
print(100 * upper_hemisphere_fraction(pattern), calc.power["efficiency"])
```

The axes are X east, Y north and Z up. NEC theta is measured down from zenith, and NEC phi increases from east toward north. Compass azimuth increases clockwise from north. `nec_angles()` and `compass_angles()` in `src.nec.model` convert between these systems.

- `sample_at(pattern, azimuth_deg, elevation_deg)` and `sample_at_nec(pattern, theta_deg, phi_deg)` retrieve a sample. `samples_at(pattern, directions)` retrieves multiple (azimuth, elevation) pairs in the requested order. `total_gain_db()` returns the reported total for a compass direction.
- `azimuth_cut(pattern, elevation_deg)` sorts available samples by compass azimuth between 0° and 360°. `elevation_cut(pattern, azimuth_deg)` sorts available samples by increasing elevation on the specified bearing. Cuts can represent selective requests and can be incomplete.
- `select_samples(pattern, AngularRegion(elevation_deg=(low, high), azimuth_deg=(start, end)))` selects inclusive bounds in report order. Azimuth follows increasing compass bearing and wraps through north if needed. For example, (350, 10) selects a north-facing sector. Omit azimuth bounds to use all bearings. (0, 360) also spans a full revolution, while (0, 0) selects north only.
- `sampled_peak(pattern, region=None, field_tiebreak=False)` selects the highest printed total gain. On a tie it uses the first sample in report order by default. Enable field tie-breaking to choose the largest squared field magnitude among tied samples in the same pattern. Use `compass_angles()` to display the sample direction. A sampled peak is limited by the grid and the underlying model.

Lookup is exact to 10 decimal places to accommodate arithmetic roundoff, with periodic phi. Directions are not rounded to the solver's printed grid spacing. A missing point or missing cut raises `PatternError`. Repeated raw directions or conflicting gain rows at equivalent periodic endpoints also raise `PatternError`. Equivalent periodic endpoints with identical gain tuples contribute only the first original row, including its fields. Pole samples at distinct azimuths remain separate because their polarization coordinate bases can differ.

## Compare directions and patterns

```python
from src.nec import parse_report
from src.nec.patterns import (
    AngularRegion, compare_patterns, front_to_back_db, gain_improvement_db,
    maximum_gain_difference,
)

def load_pattern(case):
    path = f"examples/two-element-parasitic-array/patterns/{case}/result.out"
    return parse_report(path).calculations[0].patterns[0]

single = load_pattern("81_single")
east_array = load_pattern("81_east")
mirror = load_pattern("81_mirror_east")
print(gain_improvement_db(east_array, single, 90, 20))     # 3.90 dB
print(front_to_back_db(east_array, (90, 20), (270, 20)))    # 7.98 dB
pairs = compare_patterns(mirror, east_array, mirror_axis="x",
                         region=AngularRegion(elevation_deg=(10, 40)))
print(abs(maximum_gain_difference(pairs).delta_db))
```

`directional_difference_db(pattern, first, second)` and `front_to_back_db(pattern, forward, rearward)` subtract the second direction from the first. The example uses two opposite bearings at the same elevation. A rear-sector maximum or a fully antipodal direction is a different engineering definition and must be selected explicitly.

`compare_patterns(candidate, reference, region=None, reference_floor_db=None, mirror_axis=None)` matches exact angle grids in the region and returns pairs with signed `delta_db` equal to candidate minus reference. The optional inclusive floor applies to **reference** total gain after checking grid compatibility. `maximum_gain_difference()` returns the first pair with the largest absolute delta. Comparisons require equal known gain definitions, `power` or `directivity`. They compare total gain, so polarization component bases may differ. Frequencies, solvers and geometry can differ and should be recorded with each parent result.

A mirror axis denotes the coordinate perpendicular to the reflecting plane. For an east-west reversal, `mirror_axis="x"` maps candidate phi to (180° − phi) modulo 360°. The selected region is expressed in reference coordinates. The comparison checks sampled scalar gain and preserves unmodified field vectors and polarization metadata. A selective grid checks symmetry only at its sampled directions. Use a separately justified interpolation method if exact matching is impossible.

## Field gain and integrated power

For accepted-power patterns, `field_gain_dbi(pattern, sample, accepted_power_w)` uses the complex **peak** E(theta) and E(phi) components. It computes 10 log10 of the linear gain

    G = 2*pi * r^2 * (|E_theta|^2 + |E_phi|^2) / (eta0 * accepted_power_w)

where eta0 is 376.730313668 Ω. With an explicit far-field range, the fields are in V/m and r is the range in meters. With the parser's default `range_m=None`, the fields are coefficients with exp(−jkR)/R omitted and r² is omitted from the formula. Use the sample's own parent pattern and input power, such as `calculation.power["input_power"]`. The function assumes free-space far-zone wave impedance and returns negative infinity for an exact field null. Finite field precision can resolve ties in printed dB values without increasing electromagnetic accuracy.

`upper_hemisphere_fraction(pattern)` integrates **accepted-power** gain over theta 0° through 90° and a full periodic azimuth. The grid must include zenith and horizon, at least three uniformly spaced theta rows and four uniformly spaced azimuths, and every combination on that grid. A full-sphere pattern may supply the upper hemisphere. The method converts total dB gain to linear gain, weights by sin(theta), uses radian increments, applies half weights at theta endpoints, and sums azimuth periodically without repeating the seam. Dividing the resulting solid-angle integral by 4π gives the upward space-wave fraction of accepted power. Coarse grids can miss narrow beams and nulls, so verify convergence with a finer angular grid.

Accepted-power gain references power accepted at the antenna. Directivity references total radiated power and is rejected by the field-gain and accepted-power integration functions. Realized gain also accounts for feedpoint mismatch. Feedline and matching losses belong to a separate system calculation. The upward fraction omits lower-hemisphere radiation and is distinct from NEC's power-budget efficiency and from overall antenna system efficiency. In the historical finite-ground cases, NEC reported 100% power-budget efficiency while the two upper-hemisphere integrals were 75.86% and 80.36%.

## Verification

```powershell
python -B -m unittest discover -s tests -p test_nec_patterns.py -v
python -B -m unittest discover -s tests -v
```

The pattern tests use synthetic patterns and archived reports. They check quadrature convergence on isotropic gain, archived upper-hemisphere integrals against NEC average-gain results, the dipole resonance comparison, and both parasitic-array directions and mirror grids. Optional solver tests in the general suite require `NEC_LIVE=1`.
