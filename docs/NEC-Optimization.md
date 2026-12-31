
# NEC Optimization

## Purpose

Record experimental findings, engineering principles, and design decisions concerning automated antenna optimization using NEC calculation engines.

This document complements:

- [NEC Execution](NEC-Execution.md)
- [NEC Model Generation](NEC-Model-Generation.md)

The [numerical optimization tools](Optimization-Tools.md) provide reusable Python sweeps, bracketed scalar searches, and candidate region detection. The results below document the original experiments.

## Optimization Process

Automated antenna optimization consists of repeatedly evaluating parameterized antenna designs against defined engineering objectives.

The initial experiment demonstrated the following process:

1. Define independent variables.
2. Establish parameter bounds.
3. Define an objective function.
4. Generate a numerical NEC model for a candidate design.
5. Execute the NEC calculation engine.
6. Extract the required numerical results.
7. Evaluate the objective function.
8. Select the next candidate using an appropriate numerical method.
9. Verify the resulting optimum.

The optimization process operates on the parameterized antenna description rather than directly modifying resolved NEC input cards.

## Engineering Objectives

The objective function represents the engineering purpose of the optimization.

Possible antenna objectives include:

- Resonance at a specified frequency.
- Feedpoint impedance characteristics.
- Gain in a specified direction.
- Gain over an angular region.
- Front-to-back ratio.
- Radiation efficiency.
- Bandwidth.
- Performance across multiple frequency bands.

These objectives are not necessarily equivalent.

For example, minimizing feedpoint reactance is not the same as minimizing SWR or maximizing radiation gain.

Objectives should be established explicitly for each antenna investigation.

## Constraints

Optimization variables must be distinguished from fixed parameters and engineering constraints.

Potential constraints include:

- Available mechanical support locations.
- Maximum antenna dimensions.
- Antenna height.
- Element spacing.
- Practical component values.
- Component voltage and current limits.
- Feedline characteristics.
- Acceptable losses.
- Minimum performance on particular bands.

An optimizer must not silently relax physical constraints or redefine engineering objectives to obtain a numerically superior result.

Constraints and parameter bounds should reflect the engineering problem rather than the convenience of the numerical algorithm.

## Reference Resonance Experiment

The initial optimization experiment is preserved in:

[examples/dipole-resonance](../examples/dipole-resonance/README.md)

The experiment determined the resonant wire length of the 75 ft-high reference dipole at 7.05 MHz.

### Independent Variable

Total dipole wire length.

### Fixed Parameters

| Parameter | Value |
| --- | --- |
| Height | 75 ft |
| Frequency | 7.05 MHz |
| Orientation | North-south |
| Wire diameter | 2 mm |
| Wire material | Perfect conductor |
| Ground model | Sommerfeld |
| Relative permittivity | 13 |
| Ground conductivity | 0.005 S/m |

### Search Bounds

60 to 75 ft total wire length.

### Objective

Determine the wire length at which feedpoint reactance is zero.

For scalar minimization, the objective was:

    F(length) = abs(X(length))

where X is the calculated feedpoint reactance.

For root finding, the objective was expressed directly as:

    X(length) = 0

No SWR or 50-ohm matching objective was imposed.

## Parameter Sweeps

The initial experiment evaluated 31 equally spaced wire lengths between 60 and 75 ft using increments of 0.5 ft.

The resulting reactance increased monotonically at the sampled points from approximately -190.34 ohms to +163.75 ohms.

A resonance was bracketed between:

| Length | Reactance |
| ---: | ---: |
| 68.0 ft | -3.17 ohms |
| 68.5 ft | +8.56 ohms |

Linear interpolation estimated a resonant length of 68.1351 ft.

Parameter sweeps provide useful information about the behavior of an objective function before a numerical search method is selected.

Depending on the problem, they may reveal:

- Approximate optima.
- Root brackets.
- Monotonic regions.
- Multiple local optima.
- Discontinuities.
- Sensitivity to independent variables.
- Regions of poor or unacceptable performance.

A parameter sweep can also provide an independent numerical check of an optimization result.

Such a check does not necessarily establish global optimality between sampled points or outside the search region.

## Numerical Search Methods

The initial experiment compared:

- Uniform parameter sweep.
- Golden-section scalar minimization.
- Bracketed root finding using bisection.

### Results

| Method | Segments | Best evaluated length | Feedpoint impedance | NEC evaluations |
| --- | ---: | ---: | --- | ---: |
| Uniform sweep | 41 | 68.00000 ft | 63.2565 - j3.1682 ohms | 31 |
| Golden-section minimization | 41 | 68.13525 ft | 63.6360 + j0.0015 ohms | 15 |
| Bisection | 41 | 68.13477 ft | 63.6346 - j0.0101 ohms | 9 |
| Bisection | 81 | 68.12793 ft | 63.6380 - j0.0037 ohms | 11 |

Both 41-segment searches used the bracket identified by the preceding parameter sweep.

Their evaluation counts are therefore additional to the sweep, rather than the total cost of finding and refining the optimum.

The 81-segment evaluation count includes two new endpoint calculations.

### Method Selection

Bisection was particularly appropriate for this problem because the desired result was a bracketed zero crossing of a continuous scalar quantity.

Golden-section search operated on the locally single minimum of absolute reactance.

The experiment does not establish either method as a general-purpose antenna optimizer.

Selection of a numerical method should depend on the characteristics of the engineering problem, including:

- Number of independent variables.
- Continuous or discrete variables.
- Objective function characteristics.
- Availability of derivatives.
- Presence of multiple local optima.
- Constraints.
- Numerical noise and precision.
- Cost of individual simulations.

No multivariable or global optimization method has yet been selected.

## Optimizer Convergence and Model Convergence

Convergence of a numerical optimization algorithm does not establish convergence of the underlying electromagnetic model.

The initial resonance searches reduced the search interval below 0.001 ft.

At the 41-segment bisection length, increasing the segmentation from 41 to 81 changed feedpoint reactance from -0.0101 ohms to +0.1565 ohms.

Repeating the optimization with 81 segments shifted the resonant length by approximately 0.007 ft, or 2.1 mm.

The change attributable to electromagnetic model resolution exceeded the numerical search tolerance.

The final 81-segment result was:

    Resonant length: approximately 68.128 ft
    Feedpoint impedance: 63.638 - j0.0037 ohms

This is a result for the specified numerical antenna model, not a prediction of the physical construction accuracy required to produce resonance.

Further segmentation convergence and agreement with a physical antenna have not been established.

### Potential Multiresolution Optimization

A possible future approach is to:

1. Explore the design space using relatively inexpensive electromagnetic models.
2. Identify promising candidate solutions.
3. Increase electromagnetic model resolution.
4. Refine the optimization.
5. Verify the final result using an adequately converged model.

This approach remains a hypothesis for more complex antenna optimization problems and requires further investigation.

## Selective Solver Output

NEC execution cost depends in part on the numerical results requested.

The reference dipole experiment compared three output configurations:

| Output configuration | Report size | Median process time |
| --- | ---: | ---: |
| Full one-degree radiation pattern using RP | 4,010,183 bytes | 2.12 s |
| Execution without radiation pattern using XQ | 13,010 bytes | 0.131 s |
| XQ with current listing suppressed using PT -1 | 8,930 bytes | 0.128 s |

The measurements were obtained from five interleaved runs per configuration on the local Windows computer.

All three configurations produced the same feedpoint impedance:

    57.8923 - j49.9235 ohms

Full-pattern calculations also reproduced the impedance values from the compact calculations at the optimized wire lengths.

Omitting radiation pattern generation reduced median process time by approximately a factor of 16.

Suppressing the current listing primarily reduced report size rather than execution time.

These performance measurements apply to the tested reference model and execution environment.

### Optimization Implications

During optimization, the solver should request only the numerical results needed to evaluate the objective function and constraints.

Examples include:

- Feedpoint impedance for resonance optimization.
- Gain at selected angles for directional optimization.
- Selected polarization components where relevant.
- Segment currents where required for electrical analysis.

The benefit of reduced angular sampling for radiation-based objectives remains to be quantified.

Detailed radiation patterns and additional diagnostic output may be generated during final evaluation of significant candidate designs.

The reduced-output calculation must provide equivalent values for the quantities used by the optimization.

## Parallel Evaluation

Earlier execution experiments demonstrated that multiple NEC2DXS processes can run concurrently using independent working directories.

This creates the possibility of parallel evaluation of candidate designs during:

- Parameter sweeps.
- Population-based optimization.
- Independent frequency calculations.
- Evaluation of different operating configurations.

Parallel optimization throughput, scheduling strategies, and resource consumption for realistic antenna models have not yet been investigated.

The numerical toolkit supports bounded thread-based candidate evaluation. Solver jobs retain the working-directory isolation and timeouts provided by NEC execution.

## Resonance and Radiation Performance

The optimized dipole was compared with the original 66 ft reference model.

| Accepted-power gain | Original 66 ft | Tuned 68.128 ft |
| --- | ---: | ---: |
| Peak gain at 26 degrees elevation | 7.90 dBi | 7.93 dBi |
| Broadside gain at 20 degrees elevation | 7.43 dBi | 7.46 dBi |
| Endfire gain at 20 degrees elevation | -6.25 dBi | -6.35 dBi |

The maximum difference was approximately 0.12 dB among directions where the original sampled gain was at least -40 dBi.

For this particular antenna, optimizing for resonance substantially changed the feedpoint reactance while producing very little change in accepted-power radiation performance.

This reinforces the distinction between:

- Electromagnetic radiation objectives.
- Impedance matching requirements.
- Realized gain.
- Overall antenna system performance.

Where an external matching network is available, resonance or proximity to 50 ohms may not need to be the primary optimization objective.

Practical matching range, bandwidth, voltage, current, and losses may nevertheless impose important constraints.

## Evaluation of Significant Candidate Designs

Significant candidate designs should be evaluated independently of the optimization search.

Depending on the engineering problem, evaluation may include:

- Reexecution of the selected candidate.
- Increased segmentation.
- Detailed radiation patterns.
- Frequency sweeps.
- Sensitivity to parameter tolerances.
- Comparison with a reference antenna.
- Evaluation of practical electrical and mechanical constraints.

The numerical precision reported for an optimum should not imply greater physical accuracy than justified by the model assumptions and convergence evidence.

## Reproducibility

The resonance experiment has been preserved with its original scripts, numerical models, raw solver reports, numerical summaries, optimization traces, benchmark results, and plots.

All 272 archived artifacts matched the original experimental files byte for byte.

A subsequent rerun reproduced 198 files exactly, with the remaining 74 differing only in timing information.

The 81-segment result reproduced at approximately 68.128 ft and 63.638 - j0.00374 ohms.

Independent validation using a different electromagnetic solver remains open.

The preserved experiment is a numerical reference case rather than production optimization software.

## Outstanding Investigations

Subsequent optimization investigations may address:

- Radiation-based objective functions.
- Reactive loading of parasitic elements.
- Multiple independent design variables.
- Optimization over angular regions.
- Multiple frequencies and disjoint frequency bands.
- Shared physical geometry with band-specific electrical configurations.
- Competing engineering objectives.
- Practical component constraints and losses.
- Sensitivity and robustness.
- Alternative numerical search methods.
- Parallel evaluation performance.
- Multiresolution electromagnetic modeling.

These are potential investigations rather than established implementation requirements.

## Provenance

This document records findings from the initial single-variable dipole resonance optimization experiment, subsequent reproducibility testing, and engineering discussions.

Detailed experimental evidence is maintained in the associated reference case.
