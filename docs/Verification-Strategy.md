# Verification Strategy

Establish reference cases before trusting an optimizer. Define the model, units, conventions, quantities under comparison, and acceptance tolerances in each story. Record any material disagreements between engines and investigate their sources before treating the engines as interchangeable.

| Stage | Acceptance evidence |
| --- | --- |
| Headless NEC execution | Run a standard reference dipole, record version, deck, invocation, repeatability, and failure behavior. Compare Windows and Linux runs or versioned reference outputs. |
| Geometry generation | Check resolved dimensions, tags, connections, symmetry, and segmentation. Inspect a generated deck in 4NEC2 and check convergence where required. |
| Output parsing | Compare complex port voltage, current, impedance, accepted power, and complex far-field components against reference output with documented conventions. |
| Two-port reduction | Verify reciprocity within an established tolerance. Compare reconstructed currents, power, and fields with direct NEC runs for several excitations and passive loads. |
| External circuits | Check load signs, open and short terminations, quarter- and half-wave transforms, lossy lines, and power balance against analytical or independent numerical references. |
| Finite-Q traps | Compare complex impedance and dissipated power over the relevant bands with independent calculations and representative direct NEC models. |
| State evaluation | Compare patterns, gain, current ratio, input impedance, and losses with direct loaded runs for fixed geometries. |
| Optimization | Recover a known result or agree with a fine sweep on a small example. Verify shared geometry, per-state settings, objective aggregation, constraints, sensitivity, and reproducibility. |

Numerical verification checks agreement with references. Engineering validation checks whether the model and assumptions suit the physical question, including segmentation convergence and ground or feedline sensitivity where applicable. Report field measurements separately when available, with the test conditions and uncertainty.
