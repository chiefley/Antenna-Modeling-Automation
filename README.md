
# Antenna Modeling Automation

## Purpose

This project has two principal objectives:

1. Automate the creation of antenna models.
2. Automate the optimization of antenna models, including antennas intended for operation on multiple bands.

**Before starting a new antenna investigation, consult the [Antenna Modeling Default Assumptions](docs/Antenna-Modeling-Default-Assumptions.md).**

The project uses 4NEC2 for interactive inspection and standalone NEC calculation engines in a native Windows environment. NEC-5 (64-bit) is the preferred engine for new modeling runs; NEC2DXS remains available for existing examples and cross-validation. See [NEC Execution](docs/NEC-Execution.md) for installation paths and invocation details.

The [NEC Python tools](docs/NEC-Tools.md) run resolved decks and extract numerical results from new or archived reports. Use the [NEC model generation tools](docs/NEC-Model-Tools.md) to build numerical wire decks in Python.

The [RF circuit tools](docs/RF-Circuit-Tools.md) model feedline impedance, loss, and ideal transformer terminal quantities.

The [numerical optimization tools](docs/Optimization-Tools.md) provide candidate sweeps, scalar searches, and sampled search-region detection.

The [radiation-pattern tools](docs/Radiation-Pattern-Tools.md) analyze NEC gain, directional cuts, pattern differences, and upward space-wave power.

## Current Status

The initial reusable toolkit is complete. The project is moving into engineering investigations that compose existing tools with investigation-specific code. Further tool development will follow needs and capabilities demonstrated through those investigations.

## Project Terminology

| Term | Meaning |
| --- | --- |
| Example | A demonstration or verification of a technique or capability. |
| Investigation | An engineering inquiry exploring a question or design opportunity. |
| Run | A particular execution within an investigation. |
| Candidate | A specific antenna or system configuration being evaluated. |
| Project | A longer-term effort that may encompass several investigations and eventual physical construction. |
| Story | An implementation assignment for developing or modifying software tools or project documentation. |

## Investigation Organization

Place new engineering investigations under `investigations/`. A possible starting structure is:

```text
investigations/
    investigation-name/
        README.md
        findings.md
        scripts/
        results/
```

- `README.md` describes the engineering question, objectives, assumptions, and constraints.
- `findings.md` records established findings, decisions, outstanding questions, and next steps.
- `scripts/` contains investigation-specific code.
- `results/` holds numerical models, solver reports, calculated results, and plots.

Use this structure as a starting point and adapt it as the investigation evolves. Existing examples remain preserved as historical experiments and numerical verification references.
