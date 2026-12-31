
# NEC Model Generation

## Purpose

Record established knowledge, experimental findings, and design decisions concerning automated NEC model generation and numerical result extraction.

This document complements [NEC Execution](NEC-Execution.md).

## Model Generation Approach

Antenna models can be generated programmatically from a parameterized description of their physical and electrical characteristics.

The initial experiment demonstrated the following process:

1. Define physical and electrical parameters.
2. Calculate antenna geometry.
3. Determine wire segmentation and excitation placement.
4. Generate a resolved numerical NEC input deck.
5. Execute the NEC calculation engine.
6. Extract numerical results.

The generated NEC input deck is a resolved representation of the antenna design rather than the authoritative description of its design intent.

Significant simulation results should retain the parameters and assumptions from which the numerical model was generated.

The [NEC model generation tools](NEC-Model-Tools.md) implement these steps in Python for straight-wire models. The reference experiment below records its original parameters and solver results.

## Symbolic Representation

4NEC2 supports symbolic variables and expressions within its model files.

These extensions are not interpreted directly by the NEC2DXS calculation engines.

For automated model generation and optimization, parameterization will occur outside the NEC input deck. The generated deck will contain resolved numerical values.

This approach allows the parameterized antenna description to express relationships and constraints beyond those conveniently represented by 4NEC2 symbols.

Potential examples include:

- Shared physical dimensions.
- Mechanical constraints.
- Geometrical relationships between elements.
- Conditional geometry generation.
- Frequency-dependent electrical components.
- Multiple operating configurations.
- Continuous and discrete optimization variables.

4NEC2 symbolic modeling is not a required dependency of the automated calculation process.

## Potential Symbolizer Capability

A future capability, provisionally called a Symbolizer, could generate symbolic 4NEC2 models for publication and interactive experimentation.

Where practical, symbolic models should be generated from the original parameterized antenna description rather than reconstructed from resolved numerical NEC decks.

This would preserve meaningful parameter names, expressions, symmetry, and design relationships.

Symbolization is an optional future capability, not a current project requirement.

## Units and Coordinate Conventions

The initial model generation experiment used SI units internally.

Physical dimensions supplied in feet were converted to meters before generating NEC geometry cards.

Wire diameter was converted to wire radius where required by NEC.

The experiment used the following coordinate convention:

| Axis | Direction |
| --- | --- |
| Positive X | East |
| Positive Y | North |
| Positive Z | Up |

Ground level corresponds to Z = 0.

These conventions are suitable defaults for geographically oriented antenna models.

## NEC Angular Conventions

NEC radiation pattern angles differ from conventional compass bearings and elevation angles.

Theta is measured downward from the positive Z axis.

    Elevation = 90 degrees - theta

Phi is measured in the XY plane from positive X toward positive Y.

Using the coordinate convention above:

| NEC phi | Direction |
| ---: | --- |
| 0 degrees | East |
| 90 degrees | North |
| 180 degrees | West |
| 270 degrees | South |

Conventional compass azimuth, measured clockwise from north, can be calculated as:

    Compass azimuth = (90 degrees - phi) modulo 360 degrees

Angular conventions must be explicit when generating pattern requests, extracting results, or comparing performance in specified geographic directions.

## Reference Dipole Experiment

The initial experiment is preserved in:

[examples/reference-dipole](../examples/reference-dipole/README.md)

The experiment demonstrated parameterized geometry generation, headless solver execution, numerical extraction, and reproducibility.

### Physical and Electrical Parameters

| Parameter | Value |
| --- | --- |
| Antenna | Horizontal center-fed dipole |
| Total wire length | 66 ft |
| Reference height | 75 ft |
| Alternate height | 50 ft |
| Wire diameter | 2 mm |
| Wire material | Perfect conductor |
| Orientation | North-south |
| Frequency | 7.05 MHz |
| Ground model | Sommerfeld |
| Relative permittivity | 13 |
| Ground conductivity | 0.005 S/m |
| Reference segment count | 41 |

The ground parameters are reference values and do not represent measured soil properties at any particular antenna site.

### Generated NEC Deck

The reference model was generated as follows:

    CM 66 ft center-fed PEC dipole at 75 ft
    CM SI geometry: x east, y north, z up
    CE
    GW 1 41 0 -10.058400 22.860000 0 10.058400 22.860000 0.001000
    GE 1
    GN 2 0 0 0 13 0.005
    EX 0 1 21 0 1 0
    FR 0 1 0 0 7.05 0
    RP 0 91 360 1000 0 0 1 1
    EN

The generated deck contains no symbolic expressions or 4NEC2-specific parameter definitions.

## Segmentation

Segmentation is part of the numerical representation of an antenna and must not be confused with its physical geometry.

For the reference dipole, an odd number of equal-length segments allowed the voltage excitation to be applied at the exact center of the wire.

The experiment evaluated 21, 41, and 81 segments.

At 41 segments:

- Segment length was approximately 0.491 m.
- Segment length was approximately 0.0115 wavelength.
- The excitation was placed on segment 21.

Increasing the segment count from 41 to 81 produced:

- A change of approximately 0.22 ohm in complex feedpoint impedance.
- No change in peak gain at the reported precision.
- A maximum gain difference of approximately 0.01 dB for sampled gains at or above -40 dBi.

These results support the use of 41 segments for this particular reference experiment.

They do not establish universal segmentation requirements for other antennas.

Convergence should be investigated for models whose geometry, loading, coupling, or required numerical accuracy warrants it.

## Numerical Result Extraction

The experiment demonstrated programmatic extraction of:

- Complex source voltage.
- Complex source current.
- Complex feedpoint impedance.
- Accepted input power.
- NEC power-budget entries.
- Structure and network losses.
- Total far-field gain.
- Radiation pattern samples.
- Peak sampled gain and direction.

The radiation pattern request generated 32,760 samples over the upper hemisphere using one-degree angular increments.

Individual elevation and azimuth cuts were extracted from these samples.

The peak reported gain is the maximum on the sampled angular grid, not necessarily the exact continuous-pattern maximum.

The [NEC Python tools](NEC-Tools.md) provide reusable extraction for both archived and newly calculated reports.

## Electrical Quantities and Normalization

The experiment verified the reported feedpoint impedance against:

    Z = V / I

Using peak voltage and current phasors, accepted input power was verified against:

    P = 0.5 Re(V I*)

where I* is the complex conjugate of I.

Voltage and current conventions must be established before combining electromagnetic results with external circuit calculations.

## Gain and Efficiency

The following quantities must be distinguished when interpreting calculation results:

- NEC power-budget efficiency.
- Power radiated into upper-hemisphere space waves.
- Antenna gain referenced to accepted feedpoint power.
- Realized gain accounting for source mismatch.
- Overall system performance accounting for feedline, matching networks, and other external losses.

In the reference experiment, NEC reported 100% power-budget efficiency because no structure or network losses were modeled.

This figure did not include a separate accounting of soil losses.

Integration of the upper-hemisphere gain pattern indicated that approximately 75.9% of accepted power was represented by the upward space-wave radiation for the 75 ft model.

The corresponding result for the 50 ft model was approximately 80.4%.

The integration results were checked against NEC's built-in average-gain calculation.

These figures describe different quantities and must not be used interchangeably.

No feedline, matching network, or source mismatch was included in the reference experiment.

## Reference Results

| Quantity | 75 ft model | 50 ft model |
| --- | ---: | ---: |
| Feedpoint resistance | 57.89 ohms | 79.18 ohms |
| Feedpoint reactance | -49.92 ohms | -48.91 ohms |
| Accepted power at 1 V peak | 4.9532 mW | 4.5709 mW |
| NEC power-budget efficiency | 100% | 100% |
| Upper-hemisphere space-wave power fraction | 75.9% | 80.4% |
| Peak total gain | 7.90 dBi | 6.20 dBi |
| Peak broadside elevation | 26 degrees | 39 degrees |
| Broadside gain at 20 degrees elevation | 7.43 dBi | 3.88 dBi |

Changing the height from 75 ft to 50 ft reduced broadside gain at 20 degrees elevation by 3.55 dB and increased the peak radiation elevation by 13 degrees.

This illustrates why optimization objectives may need to evaluate gain at specified elevations or over angular regions rather than simply maximizing peak gain.

## Verification and Reproducibility

The experiment established the following:

- Regenerating the model with a different height produced the intended geometrical change and corresponding electrical and radiation pattern changes.
- The 500-segment and 1,500-segment NEC2DXS executables produced identical numerical results for the reference model.
- Segmentation convergence was investigated.
- Impedance and accepted power were independently checked using extracted complex voltage and current.
- Integrated upper-hemisphere gain was checked against NEC's built-in average-gain calculation.
- A manual 4NEC2 calculation of the 50 ft model produced the same reported feedpoint impedance: 79.1755 - j48.9091 ohms.
- Reproduction of the preserved experiment generated 29 byte-identical files and seven raw reports differing only in calculation timing.

The agreement with 4NEC2 confirms consistency with the existing interactive modeling workflow for the checked impedance result.

Agreement between NEC2DXS executables and the 4NEC2 front end does not constitute independent validation using a different electromagnetic solver.

The experiment has not been compared with physical antenna measurements.

## Preserved Reference Artifacts

The reference experiment includes:

- Original experimental Python scripts.
- Generated NEC input decks.
- Raw calculation reports.
- Console logs.
- Numerical summary in JSON format.
- Radiation pattern CSV files.
- Segmentation convergence cases.
- Alternate executable verification cases.
- Average-gain verification cases.
- Reproduction instructions.

These artifacts are retained in Git as numerical references for future development and verification.

The experimental scripts are not designated as production software.

## Outstanding Questions

Subsequent investigations may address:

- Representation of more complex antenna geometries.
- Multiwire junctions and excitation placement.
- Loaded wires, traps, and transmission lines.
- Frequency-dependent model generation.
- Multiport electromagnetic characterization.
- General-purpose numerical result extraction.
- Angular sampling requirements for optimization.
- Model validation and segmentation convergence criteria.
- Appropriate representations of parameterized antenna designs.

## Provenance

Initial model generation investigation: 2026-12-27.

This document records the results of the Codex dipole generation experiment, subsequent reproducibility testing, human verification using 4NEC2, and engineering decisions established through project discussions.

Detailed experimental artifacts and reproduction instructions are maintained with the reference case.
