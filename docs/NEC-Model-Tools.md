# Generate numerical NEC decks with Python

Use Python 3.10 or later from the repository root. The generator uses the standard library and works independently of either NEC solver.

## Build and run a model

```python
from pathlib import Path

from src.nec import run
from src.nec.model import Geometry, Model, Output, PatternGrid, VoltageSource, feet, mhz, reflect

geometry = Geometry()
tip = (0, feet(33), feet(75))
wire = geometry.add_wire(reflect(tip, axis="y"), tip, radius_m=0.001, segments=41)
model = Model(
    geometry=geometry,
    sources=(VoltageSource(wire.center()),),
    frequency_hz=mhz(7.05),
    description="66 ft north-south dipole at 75 ft",
    output=Output(patterns=(PatternGrid.direction(azimuth_deg=90, elevation_deg=20),)),
)

print(model.deck())
scratch = Path("scratch")
scratch.mkdir(exist_ok=True)
deck = model.write(scratch / "dipole.nec")
job = run(deck, job_root=scratch / "jobs",
          expected_frequencies_mhz=[f / 1e6 for f in model.frequencies_hz()])
print(job.report.calculations[0].sources[0].impedance_ohm)
```

`Model.deck()` returns complete ASCII deck text. `Model.write(path)` writes the same deck and returns its path. Identical model inputs produce identical card sequences. `run()` copies the submitted deck into its job directory. See [NEC execution and result extraction](NEC-Tools.md).

## Geometry, units and segment references

Endpoints are XYZ triples in meters, with +X east, +Y north, +Z up and ground at Z = 0. Supply wire **radius** in meters. Use `feet(value)`, `inches(value)`, and `mhz(value)` for unit conversions. The model takes Hz and writes the NEC FR frequency fields in MHz.

- `Geometry.add_wire(start, end, radius_m=..., segments=..., tag=None)` returns a `Wire`. An omitted tag is one greater than the largest existing tag. Explicit tags must be positive and unique. Insertion order determines GW card order.
- `Geometry.add_path(points, radius_m=..., segments=...)` returns the wires between successive points. Pass one common segment count or a count per edge. Matching endpoints give connected geometry. Separate calls can create disconnected elements or connect to an existing wire by reusing its endpoint.
- `reflect(point, axis="x"|"y"|"z", coordinate_m=0)` mirrors a point across the specified plane. Use ordinary Python expressions or functions for dimensions and symmetry.
- `segments_for(length_m, max_segment_m, odd=False)` gives the smallest count under a specified segment-length limit, optionally rounded upward to an odd count. Applying a common target segment length to connected wires gives comparable segment lengths.
- `wire.segment(number)` and `wire.center()` return tag-relative `Segment` references for EX and LD. Relative indices start at 1 on each wire. `center()` requires an odd segment count. In the supported GW-only geometry, `geometry.global_segment(reference)` gives the one-based solver index used in source and current reports. Recompute references when regenerating geometry, especially after changing segmentation or wire order.

To build a doublet with dropped ends, add a horizontal wire spanning the allowed width. At each end, reuse the endpoint as the start of a downward wire. Use half of the remaining total length for each drop. To build a parasitic array, add two parallel disconnected wires, excite the driven wire and add a series load at the parasitic wire's center. Working builders for both are in [the model tests](../tests/test_nec_models.py).

Structural checks cover finite coordinates, positive lengths and radii, integer counts, unique tags, valid references, and numerical ranges. Check junction placement, overlapping or crossing wires, thin-wire assumptions and segmentation convergence for the intended electrical model.

## Excitation and loading

Pass one or more `VoltageSource(location, voltage_v=1+0j)` values to `Model.sources`. The source is a complex peak voltage. Identify each location with a `Segment` from its wire. Wire conductivity is ideal unless a load models loss.

| Constructor | NEC card and interpretation |
| --- | --- |
| `Load.series_rlc(location, resistance_ohm=0, inductance_h=0, capacitance_f=0)` | LD 0. Lumped series RLC. Zero capacitance omits the capacitor term. NEC evaluates the reactive terms at each frequency. |
| `Load.series_impedance(location, impedance_ohm)` | LD 4. Prescribed complex impedance in ohms, constant over a sweep. |
| `Load.distributed_inductance(wire, henry_per_m, first=0, last=0)` | LD 2. Series inductance in H/m over a tag-relative inclusive segment range. Both indices zero cover the whole wire. |
| `Load.conductivity(wire, siemens_per_m)` | LD 5. Entire round wire, using the modeled radius and nonmagnetic conductor conductivity. Verified to produce wire loss in NEC-5 x13 and structure loss in NEC2DXS Build 2.7. |

For an insulated conductor, call `insulated_wire(conductor_radius_m, jacket_radius_m, relative_permittivity)`. Use its `radius_m` as the geometry radius and apply `Load.distributed_inductance(wire, approximation.inductance_h_per_m)`. This reproduces the doublet approximation for a round conductor with a uniform concentric lossless dielectric jacket. With conductor radius a, outer radius b, and relative permittivity er, the effective radius is a × (b/a)^(1 − 1/er). The added inductance is 2e−7 × ln(effective radius/a) H/m. The helper models neither dielectric nor conductor losses. Applying LD 5 to an effective radius changes the radius used in its loss calculation. The combined approximation and any conductivity correction require separate verification.

For a load specified only as a reactance at one frequency, use a physical L or C when that is the intended component. For an impedance that varies according to an external table, regenerate a single-frequency deck with the appropriate LD 4 value for each frequency.

## Ground and frequencies

`Ground()` is Sommerfeld finite ground with relative permittivity 17 and conductivity 0.007 S/m, the project's Pastoral preset. Use `Ground(13, 0.005)` for the historical cases shown here. Set `ground=None` for free space. Set conductor dimensions and material explicitly for the investigation. See [project assumptions](Antenna-Modeling-Default-Assumptions.md).

Supply `frequency_hz` as a single value, a `Sweep(start_hz, count, step_hz)` with a positive increment, or a tuple of positive frequencies in calculation order. A regular sweep with one output action uses a single FR card. An explicit list uses one FR/action group per frequency. Multiple RP requests also use one FR group per frequency, since an immediately repeated RP after a multi-frequency sweep applies to its last frequency in the verified engines.

## Output requests

`Output()` requests source impedance and power using XQ with PT -1. Set `segment_currents=True` to retain the default full wire-current listing. Supply a tuple of `PatternGrid` values to generate RP mode 0 instead of XQ.

- One compass direction at explicit range: `PatternGrid.direction(90, 20, range_m=100)`.
- Azimuth cut at 20° elevation: `PatternGrid(70, 0, phi_count=360, phi_step_deg=1)`.
- Elevation cut toward the east: `PatternGrid(0, 0, theta_count=91, theta_step_deg=1)`.
- One-degree upper-hemisphere grid: `PatternGrid(0, 0, 91, 360, 1, 1)`. Use 181 theta samples for a full sphere in free space.
- Use multiple grids for unrelated directions or cuts, listed in the desired output order. The default range of zero requests the solver's far-field coefficients. Use a positive `range_m` for field values at a specified far-field distance.

Theta is measured down from +Z. Phi starts at east and increases toward north. Compass azimuth starts at north and increases toward east. `nec_angles(azimuth_deg, elevation_deg)` converts to (theta, phi) and `compass_angles(theta_deg, phi_deg)` converts back. Grids use 0.01° precision, aligning with the report's printed angle resolution.

## Verification and coverage

The tools generate GW wire geometry with EX voltage sources, the listed LD loads, free space or GN 2 ground, additive FR sweeps, PT, XQ, and RP mode 0. They have been exercised with NEC-5 x13 and NEC2DXS Build 2.7. Choose an engine with sufficient segment capacity. Surface patches, buried-wire workflows, specialized NEC cards, near fields and solver-specific geometry transforms remain outside the verified subset.

```powershell
python -B -m unittest discover -s tests -v
$env:NEC_LIVE = "1"
python -B -m unittest discover -s tests -v
Remove-Item Env:NEC_LIVE
```

Without NEC_LIVE the tests check generated cards, geometry, segment references, units, angular conversions and archived results. Live model tests write decks in temporary directories and compare results with same-engine archived reports for the dipole, resonance case, parasitic array, and both straight and dropped doublets. The impedance comparison allows 0.02% relative or 0.002 ohm absolute to cover printed precision and archival geometry rounding. Wire current and total gain comparisons allow 0.2 µA and 0.021 dB respectively. The live suite additionally checks variable versus fixed loading, conductivity, and multiple voltage sources.
