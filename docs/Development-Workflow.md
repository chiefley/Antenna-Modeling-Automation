# Development Workflow

Write small, independently verifiable stories before implementation. Put shared software stories in `stories/` and antenna investigations in the relevant `projects/<project>/stories/` directory. Each story should give an unfamiliar agent enough context to execute it from the repository alone.

A story specifies the objective and scope, necessary inputs and assumptions, expected outputs, and acceptance checks. Identify reference models, comparison quantities, and numerical tolerances before implementation. Engineering stories also identify the baseline, physical constraints, success criteria, and relevant uncertainties. Record any approved changes to objectives or constraints with rationale.

Start with reference execution and preserve the deck, solver identity, and comparison evidence. Build geometry generation and parsing against those references, then validate circuit calculations and field reconstruction before using them in optimization. Use sweeps and small cases to establish expected behavior. Extract shared capabilities as antenna investigations demonstrate the need.

Keep transient run output separate from enduring evidence. Store antenna-specific inputs, configurations, and findings under the corresponding project. Record decisions and their rationale in the appropriate decision record. Close each task with the files changed, material decisions, verification performed, and open questions. Follow the Git authorization policy in [AGENTS.md](../AGENTS.md).

## Proposed software backlog

Refine these candidates into individual stories before implementation. The [verification strategy](Verification-Strategy.md) describes the evidence expected for each capability.

| ID | Story |
| --- | --- |
| S01 | Reproducible headless NEC execution |
| S02 | Parameterized NEC model generation |
| S03 | Solver output parsing |
| S04 | Two-port and complex field basis validation |
| S05 | External line and termination circuits |
| S06 | Single-state termination evaluation |
| S07 | Single-band optimization against a reference sweep |
| S08 | Multiband and multistate optimization on a small example |
| S09 | Finite-Q trap modeling |
