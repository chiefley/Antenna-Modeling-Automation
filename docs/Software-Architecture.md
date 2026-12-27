# Software Architecture

The initial design separates electromagnetic characterization, external circuit calculations, numerical optimization, and reporting. Antenna projects supply geometry, configurations, frequency and state requirements, constraints, and objectives. The validated program runs independently of the development agent.

| Area | Responsibility |
| --- | --- |
| `src/nec/` | Emit standard NEC-2 decks, execute solvers through a small interface, and parse numerical results. Platform adapters handle executable discovery, invocation, input/output, errors, and version reporting. |
| `src/circuits/` | Transform external loads through lines, evaluate component and trap impedances, solve port currents, and account for losses and power. |
| `src/optimization/` | Evaluate candidate states and shared geometry under project-defined objectives and constraints. |
| `src/visualization/` | Produce plots and comparisons from documented numerical outputs. |

## Electromagnetic and circuit boundary

For fixed geometry, trap parameters, environment, and frequency, characterize the two differential feedpoints with an impedance matrix, `V = Z I`. With both antenna currents directed into the antenna and a passive impedance `ZL` at port 2, `I2/I1 = -Z21/(Z22 + ZL)` for port 1 driven. Obtain the impedance matrix and complex far-field basis from two linearly independent excitations. For voltage excitation runs, use the resulting port-current matrix to recover the unit-current basis.

Reuse that characterization when varying external loads or drive ratios. Recompute it when frequency, geometry, modeled trap parameters, or relevant environmental conditions change. Combine complex vector field components before calculating normalized gain or power. Use external lines for the initial differential model and a separate electromagnetic model with explicit conductors and returns for common-mode operation.

For an ideal lossless line, its antenna-end impedance follows `ZL = Z0 * (ZT + j*Z0*tan(theta)) / (Z0 + j*ZT*tan(theta))`, where `ZT` is the ground-end load and `theta = 2*pi*f*length/(c*velocity_factor)`. Use the limiting forms for special electrical lengths and open/short cases. A passive termination can constrain achievable current ratios even when the line can transform the desired reactance.

## Optimization

Start with sweeps and low-dimensional cases. The proposed multiband design has an outer search over shared geometry and trap parameters, an electromagnetic characterization at each required frequency, and an inner search over feasible feed or termination settings for each switch state. Score states across the required bandwidth and combine them using the documented project objective, baseline, and constraints. Favor designs with stable performance and practical components. Select search methods and tolerances as the reference cases establish what is needed.
