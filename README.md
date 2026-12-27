# Antenna Modeling Automation

Build reusable software for modeling, evaluating, and optimizing wire antennas, especially multiband and reconfigurable arrays. NEC is the proposed electromagnetic solver. Python will coordinate simulations, model external circuits, evaluate objectives, and produce results for inspection. 4NEC2 remains useful for geometry inspection, visualization, and reference runs.

The first application is [Phased Dipoles](projects/phased-dipoles/README.md), a switchable east/west HF array constrained by four existing trees at WA1X's Ohio QTH. The repository is at the planning stage. Solver integrations, validated models, and optimization results are pending.

## Governing documents

| Document | Scope |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Working-directory, Git, and agent collaboration policy |
| [Development environment](docs/Development-Environment.md) | Local, cloud, Windows, and Linux workflows |
| [Tools and dependencies](docs/Tools-and-Dependencies.md) | Proposed toolchain, solver adapters, and dependency records |
| [Modeling standards](docs/Modeling-Standards.md) | Geometry, units, numerical conventions, and provenance |
| [Development workflow](docs/Development-Workflow.md) | Story scope, acceptance criteria, and review |
| [Verification strategy](docs/Verification-Strategy.md) | Reference cases, tolerances, and validation order |
| [Software architecture](docs/Software-Architecture.md) | Boundaries between NEC, circuits, optimization, and visualization |
| [Design decisions](docs/Design-Decisions.md) | Direction, rationale, and open decisions |

## Repository layout

Shared software stories belong in `stories/`. Shared code belongs in `src/nec/`, `src/circuits/`, `src/optimization/`, and `src/visualization/`, with regression tests in `tests/` and reusable reference cases in `examples/`. Each directory under `projects/` owns its antenna requirements, engineering stories, models, configurations, and enduring results.

The first software milestone is a reproducible headless run of a standard NEC reference dipole. Follow it with model generation, output parsing, and numerical verification before introducing optimization.
