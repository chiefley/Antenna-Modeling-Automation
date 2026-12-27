# Phased Dipoles

Evaluate a switchable east/west HF array at WA1X's wooded northeastern Ohio QTH using four existing trees. Establish the existing doublet as the baseline. No configuration has been selected or simulated as part of the project. Follow the shared [modeling standards](../../docs/Modeling-Standards.md) and [verification strategy](../../docs/Verification-Strategy.md).

## Site and mechanical constraints

The starting geometry is reported by Dudley and awaits a survey. A roughly 100 ft north–south horizontal doublet hangs between two trees at about 75 ft. Two other trees support an east–west rope about 30 ft across that holds the center insulator. The existing center can move east to make room for a second element to its west. Usable center separation may be less than the nominal 30 ft. Wire ends can converge toward common north and south supports with electrical isolation, forming a shallow diamond. A full-size 80 m element may need roughly 15 ft of end droop per side, depending on placement, loading, and geometry.

Start with x east, y north, z up, and ground at z = 0. Use SI units internally. The wooded site has reported thick, wet clay soil. Set explicit ground parameters and evaluate sensitivity to plausible values.

Route independent nominal 300 Ω balanced lines from the feedpoints to a ground-accessible control box. The discussed line length is about 75 ft. Record actual routing, length, velocity factor, loss, and moisture sensitivity. Locate practical switching, termination, and matching hardware at the box. Coiling surplus twinlead is impractical. Added coax and baluns require an engineering justification.

## Performance objectives

- Prioritize useful directional improvement over the existing doublet on 80 m at DX elevations, with additional useful gain on 40 m and 30 m. Evaluate a tentative 10–30° elevation range and choose the CW frequencies and bandwidths before optimizing.
- Provide switchable east/west coverage with a useful angular width. Evaluate elevation and azimuth patterns, front-to-back behavior, and bandwidth. Preserve acceptable use on other bands, where the existing doublet already has higher-order patterns.
- Evaluate realized gain with modeled feedline, trap, termination, and matching losses, along with efficiency and practical component voltage and current. Establish minimum improvements, acceptable degradation by band, and objective weights before the search.
- Treat active phasing and a 160 m top-loaded vertical as later investigations.

## Candidate configurations

| Candidate | Starting hypothesis and constraints |
| --- | --- |
| A. Existing doublet plus one 80 m parasitic wire | Move the driven center east and place the independent parasitic element west. A switched load at the box controls induced current. Evaluate converging ends and possible tails. A center current minimum may limit 40 m control, and 30 m behavior requires modeling. |
| B. Existing doublet plus a multiband parasitic fan | Use 80/40/30 m wires at a common feedpoint with one independent line and electrically isolated end supports. A roughly 23 ft 30 m leg limits how far sideways it can reach. |
| C. Two mirror-image 80/40/30 m fans | Use independent balanced lines and a nonconductive central longitudinal rope for intermediate, electrically isolated attachments. At nominal 30 ft center spacing each fan reaches 15 ft toward the centerline. Illustrative wire lengths are 132, 66, and 46 ft. For a 100 ft north/south span the geometry suggests roughly 14 ft tails on 80 m and roughly 59/35 ft end-support separations on 40/30 m. Check interaction and higher-band patterns. |
| D. Two mirror-image trapped 80/40/30 m dipoles | Use a 30 m inner trap and a 40 m outer trap on each leg, eight traps total. Low-frequency inductive loading may reduce the required 80 m span. Compare wire count, coil weight, strain relief, losses, and voltage stress with the fan and simple parasitic cases. |

### Trap starting values

Begin by testing resonances 10% below each lower band edge, with an exploratory 5–15% range where feasible. Use 40 pF at 6.300 MHz with ideal inductance 15.95 µH for the 40 m trap and 30 pF at 9.090 MHz with ideal inductance 10.22 µH for 30 m. These are provisional values. Evaluate effective capacitance including strays, frequency-dependent coil Q, finite loss, position, wire lengths, detuning, and L/C ratio. Optimize for useful current distributions and realized performance. A tuner at the control box handles matching.

## Electrical modes

Begin with one differentially driven antenna and a passive load on the other. Compare swapping ports with changing termination to obtain reflector or director behavior. Consider switched L, C, series or parallel LC, open, and short loads, with real Q, parasitics, and tolerances. For single-element higher-band operation, model the remaining element and its line even with an open at the box, since line transformation and induced currents can change the pattern. Characterize which current ratios practical passive loads can achieve before exploring active drive of both ports.

For the optional 160 m mode, investigate joining the twinlead conductors at the box and exciting common-mode current against radials, with the horizontal wires providing top loading. Include the physical lines and ground return in a separate electromagnetic model. At 75 ft the vertical height is roughly 0.14 wavelength on 160 m.

## Investigation backlog

These are candidates for individual engineering stories. Define acceptance tolerances and input configurations before executing them.

| ID | Investigation | Expected evidence |
| --- | --- | --- |
| E01 | Existing doublet baseline | 80/40/30 m patterns and gain with recorded geometry, convergence, and ground sensitivity |
| E02 | Simple parasitic geometry | Spacing, end convergence, length, and termination sweeps with quantified gain and pattern changes |
| E03 | Fan and trap alternatives | Practical comparisons under shared site constraints and consistent loss assumptions |
| E04 | Active phasing | Comparison with passive operation at consistent power normalization, using realizable feed settings |
| E05 | Top-loaded vertical | 160 m low-angle performance from an explicit common-mode and radial model, with comparison antennas where data exist |

Before refining the site model, confirm tree and attachment coordinates, support heights, wire material, gauge, lengths, center travel, end clearance, and central-rope feasibility. Confirm the feedline and control-box details, choose soil parameter ranges, and define acceptable performance and component limits. Reconcile any recovered earlier site document with the reported geometry here.

Keep formal investigations in `stories/`, supporting engineering records in `docs/`, model decks in `models/`, run inputs in `configurations/`, and enduring evidence in `results/`.

## Design references

- Trap measurements and off-resonance operation. [W8JI](https://w8ji.com/traps.htm)
- Capacitance starting heuristic and practical trap construction. [PA0FRI](https://www.pa0fri.com/Ant/W3DZZ/w3dzztrap%20eng.htm), [HF Kits](https://www.hfkits.com/construction-manual-antenna-trap-v2/)
- Trap modeling. [L. B. Cebik, W4RNL](https://www.antentop.org/w4rnl.001/trap.html)
- Historical switched-reactance parasitic array example. [Ham Radio, October 1980](https://electronicsandbooks.com/edt/manual/Magazine/H/Ham%20Radio%20Magazine%20US/Ham%20Radio%20Magazine%201980/10%20October%201980.pdf)
