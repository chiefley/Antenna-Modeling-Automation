# Design Decisions

The following decisions establish the initial direction. Integration and numerical acceptance still require the evidence described in the [Verification Strategy](Verification-Strategy.md).

| Direction | Rationale |
| --- | --- |
| Use NEC-2 as the electromagnetic foundation, with Python for orchestration and 4NEC2 for inspection and reference runs. | Reuse an established wire-antenna solver and focus shared software on analyses and searches that span circuits, bands, and switch states. |
| Put solver-specific behavior behind a small adapter and generate resolved standard decks. | Keep the modeling and optimization code portable and make engine comparisons reproducible. |
| Separate differential electromagnetic characterization from external circuit evaluation. | Reuse complex port and field data across load or drive settings. Validate the reduction against direct runs. |
| Give each antenna project authority over its own geometry, constraints, and objectives. | Shared tooling must accommodate different physical problems without prescribing a solution. |
| Grow abstractions through verified stories and antenna investigations. | Reference cases establish numerical behavior and reveal which features are reusable. |
| Keep numerical execution and engineering records independent of AI providers. | Software, models, and evidence remain usable across local and cloud workflows. |

Open decisions include the reference NEC implementation, Windows adapter, supported dependency versions, comparison tolerances, generated-artifact storage and licensing policy, and optimization methods. Site measurements, operating objectives, and selection among antenna configurations belong in the [Phased Dipoles project](../projects/phased-dipoles/README.md).

When a decision changes, record the date, rationale, supporting evidence, and affected documents or configurations. Keep the history of superseded decisions when it explains existing artifacts.
