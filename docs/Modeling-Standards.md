# Modeling Standards

Use SI units internally and allow explicit field units such as feet at input boundaries. State coordinate origin, axis directions, ground reference, and angular conventions. Record conductor material and dimensions, support geometry, wire connectivity, segment counts, feedpoints, load placement, and ground parameters. Use standard NEC-2 decks with resolved values and check tags, connections, and segmentation. Document symmetry assumptions and test their consequences where they affect results.

Label measured dimensions, reported geometry, estimates, hypotheses, and optimized values distinctly. Keep an antenna project's constraints and assumptions with that project. Document model fidelity limits, including ground and feedline approximations. Treat any change in geometry, constraints, or objective as an explicit change to the comparison.

Document source and current orientation, phasor and polarization conventions, field normalization, and power reference. For a differential antenna two-port, define both antenna currents into the antenna. Use consistently normalized complex vector field components for superposition. Compute gain and power after combining fields, and record the normalization and included losses for each comparison. Define realized-gain comparisons at the same reference plane with documented available power and loss assumptions.

For differential feedlines, document characteristic impedance, length, velocity factor, loss, and routing assumptions. Check the electromagnetic approximation if line radiation or coupling may materially affect results. Explicit common-mode models must include the physical conductors and return paths. For traps and termination components, record Q, parasitics, tolerance, and voltage/current limits where modeled.

Preserve the resolved input deck, configuration, code revision, solver identity and version, objective definition, numerical settings, assumptions, and significant results. Record any random seed used. Keep uncertainty and sensitivity alongside the results so another reader can reproduce the comparison and see which inputs are provisional.
