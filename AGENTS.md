
# Repository Instructions

## Project Status

Read [README.md](README.md) for the project objectives and current status.

The initial reusable toolkit is complete, and the project is moving into engineering investigations. Do not assume that a software architecture, development methodology, or technology stack has been established unless explicitly documented.

## Agent Responsibilities

- Perform requested investigations, experiments, and implementation tasks.
- For NEC modeling runs, read [NEC Execution](docs/NEC-Execution.md) first. Prefer the verified 64-bit NEC-5 engine for new investigations and retain NEC2DXS for existing cases and cross-checks. Record the engine and version used.
- Avoid speculative architecture and unnecessary abstractions.
- Do not treat experimental code as production software.

## Use of Established Tools

Review the reusable tools documented in the [README](README.md) before implementing functionality for an investigation. Prefer established, tested tools when they meet the engineering need. Consult their documentation for assumptions, units, and limitations. Compose them freely with investigation-specific code and reuse existing functionality.

When a capability is missing, develop it experimentally within the investigation and record opportunities for future refactoring once the need has been demonstrated. Keep investigation-specific adaptations local when they adequately address the need.

The project uses a toolkit approach. Investigators choose their numerical methods, engineering objectives, and how they organize the work.

## Investigation Assumptions

Consult the [Antenna Modeling Default Assumptions](docs/Antenna-Modeling-Default-Assumptions.md) before starting a new antenna investigation. Investigation-specific requirements take precedence over project defaults. Record the assumptions actually used and any deviations from the defaults.

## Deployment Sites

The `deployment-sites/` directory contains descriptions of physical locations and infrastructure available for antenna deployment. Keep site descriptions independent of particular antenna designs.

When an investigation specifies a deployment site, consult its documentation and apply the relevant information and physical constraints. Site-specific information takes precedence over general project defaults where applicable. Treat an investigation as site-specific only when it identifies a deployment site.

## Conducting Investigations

- Preserve enough context to resume the work in a future session without relying on conversation history.
- Record the engineering question, objectives, constraints, assumptions, findings, decisions, and outstanding questions.
- Preserve significant numerical results and the information needed to reproduce them.
- Distinguish verified findings from assumptions, hypotheses, and recommendations.
- Let the investigation's organization and methods evolve as the work develops.

Recording findings and maintaining investigation-specific documentation are part of normal investigation work and require no separate authorization. Changes to project-wide engineering policies, architectural decisions, or authoritative tool documentation require explicit authorization.

## Repository Policy

Use the local Git working directory for project artifacts.

Agents may read repository contents, inspect Git status and diffs, and make requested filesystem changes.

Staging, committing, pushing, merging, and modifying the remote repository require explicit authorization.

Leave changes uncommitted for human review.

Report significant findings, files created or modified, outstanding questions, and verification performed.
