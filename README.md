
# Antenna Modeling Automation

## Purpose

This project has two principal objectives:

1. Automate the creation of antenna models.
2. Automate the optimization of antenna models, including antennas intended for operation on multiple bands.

The project uses 4NEC2 for interactive inspection and standalone NEC calculation engines in a native Windows environment. NEC-5 (64-bit) is the preferred engine for new modeling runs; NEC2DXS remains available for existing examples and cross-validation. See [NEC Execution](docs/NEC-Execution.md) for installation paths and invocation details.

The [NEC Python tools](docs/NEC-Tools.md) run resolved decks and extract numerical results from new or archived reports. Use the [NEC model generation tools](docs/NEC-Model-Tools.md) to build numerical wire decks in Python.

The [RF circuit tools](docs/RF-Circuit-Tools.md) model feedline impedance, loss, and ideal transformer terminal quantities.

The [numerical optimization tools](docs/Optimization-Tools.md) provide candidate sweeps, scalar searches, and sampled search-region detection.

The [radiation-pattern tools](docs/Radiation-Pattern-Tools.md) analyze NEC gain, directional cuts, pattern differences, and upward space-wave power.

## Current Status

The project is in the technology discovery phase.

Through experimentation, we will establish the tools, techniques, data representations, and software architecture appropriate to these objectives.

Engineering and architectural decisions will be documented as they are established.
