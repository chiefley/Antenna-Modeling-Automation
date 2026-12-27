# Antenna Modeling Automation — Project Seed
**Prepared:** 2026-12-26  
**Purpose:** Transfer the engineering context, architectural decisions, and preliminary investigation plan from the Phased Dipoles discussion into a new, independent project.

## 1. Project vision

Build a reusable, agent-assisted computational engineering environment for modeling, evaluating, and optimizing wire antennas, especially multiband and reconfigurable arrays. The initial application is an east/west directional HF array constrained by four existing trees at WA1X's Ohio QTH. Other antenna projects should be able to reuse the same numerical infrastructure.

This is not intended to be a replacement for 4NEC2's graphical interface. NEC is the proposed electromagnetic calculation engine; custom software will coordinate simulations, analyze results, model external circuits, and perform optimization problems that exceed the convenient scope of the existing 4NEC2 optimizer.

The work can begin with cloud-based coding agents and later move substantially to local coding agents or an LLM running on Dudley's RTX 3090 (24 GB VRAM). The computational software, governing documents, engineering stories, and validated models must remain independent of the particular AI model, vendor, or hosting environment.

No implementation or antenna optimization results have yet been produced in this discussion.

## 2. Governing principles

- **Agent independence:** An unfamiliar coding agent should be able to understand and execute a story from the repository alone, without access to earlier chat history.
- **Platform independence:** Avoid unnecessary dependencies on Windows, Linux, WSL, a particular cloud service, or a specific AI provider.
- **Engineering authority:** Each antenna project's own requirements, geometry, assumptions, and decisions are authoritative. The common software does not dictate the physical solution.
- **Incremental development:** Write well-formed, independently verifiable stories before implementation. Distinguish software development stories from engineering investigation stories.
- **Verification before optimization:** Establish reference cases and numerical agreement before trusting an optimizer. Compare against direct NEC runs and 4NEC2 inspection where appropriate.
- **Reproducibility:** Preserve model inputs, configuration, solver versions, code revision, objective definitions, numerical settings, assumptions, and significant results. Record units and coordinate conventions.
- **Honest constraints:** Never silently relax mechanical constraints or change objectives to obtain an apparently better result. Separate measured values, reported geometry, estimates, hypotheses, and optimized results.
- **Appropriate abstractions:** Extract reusable capabilities as actual antenna projects demonstrate the need. Do not build a universal framework speculatively.
- **Deterministic computation:** Ordinary numerical optimization and NEC execution do not require an LLM. AI assists development, investigations, and interpretation; the validated program runs independently.

## 3. Proposed repository organization

Repository/project name: **Antenna Modeling Automation**. Exact repository layout and naming remain to be established.

```text
AntennaModelingAutomation/
  AGENTS.md
  README.md
  docs/
    Development-Environment.md
    Tools-and-Dependencies.md
    Modeling-Standards.md
    Development-Workflow.md
    Verification-Strategy.md
    Software-Architecture.md
    Design-Decisions.md
  stories/                      # Shared software/development stories
  src/
    nec/
    circuits/
    optimization/
    visualization/
  tests/
  examples/
  projects/
    phased-dipoles/
      README.md
      docs/
      stories/                  # Antenna-specific investigations
      models/
      configurations/
      results/
```

Root governing documents should explain tools, environment, workflow, architecture, reproducibility, and verification standards. Each antenna folder should contain the physical problem, competing design hypotheses, objectives, constraints, model configurations, engineering stories, and findings. Project-specific agent instructions may be added when needed.

Keep raw transient outputs separate from enduring results. Decide repository policies for large or generated results, solver binaries, dependency versions, and licenses before committing such artifacts. Keep proprietary solver executables out of the repo unless redistribution is authorized.

## 4. Tools and execution environment

### Initial approach

- Python for orchestration, circuit calculations, data handling, optimization, and plots.
- NumPy/SciPy for complex linear algebra and optimization; Matplotlib or equivalent for plots; pytest for regression tests.
- Standard NEC-2 input decks emitted programmatically, with resolved values rather than dependence on 4NEC2-specific symbol extensions.
- 4NEC2 on Windows for geometry inspection, visualization, and reference simulations.
- VS Code and Git (Windows or WSL/Linux). Coding agents may use the native Windows environment or Linux.

### Solver abstraction

The optimizer should use a small solver interface with platform-specific adapters. Each adapter is responsible for executable discovery, invocation, input/output handling, errors, and version identification. The engineering and optimization layers should not depend on OS-specific paths or command syntax.

- **Linux:** NEC2C is packaged for Ubuntu 24.04. Its documented command form is `nec2c -i antenna.nec -o antenna.out`.
- **Windows:** 4NEC2 distributes native NEC-2 calculation executables (NEC2D/NEC2DXS), and the 4NEC2 manual documents noninteractive invocation of the GUI application with a model filename and the `-l` option. Actual executable behavior and availability must be verified on the installed system before selecting the Windows adapter.
- **Cloud:** Begin development in a suitable cloud/Linux environment when convenient; a native Windows local workflow should remain possible. Windows can be used for cross-checking with 4NEC2. GitHub Actions or other CI can eventually run the portable test suite.
- **Local AI:** Windows-native Codex and WSL are both options. Local LLM adoption should not require redesigning the repository or optimizer.

The proposed tools and architecture are decisions about direction, not yet verified integration. The first development story should demonstrate headless execution, parse a simple known model, and compare results from the Linux and Windows engines before treating them as interchangeable. Where a particular environment cannot run both engines, collect versioned reference outputs on the other platform.

## 5. Initial antenna project: reconfigurable phased/parasitic dipoles

### 5.1 Physical site and constraints

Reported by Dudley during this discussion:

- Existing approximately **100-foot horizontal doublet**, oriented north–south between two tall trees. The trees are not much farther apart than the wire length.
- Existing transverse support rope extends east–west between two other trees, about **30 feet apart**; it supports the doublet's center insulator.
- **Antenna height: 75 feet**, superseding earlier illustrative 45–60 ft heights discussed for other projects.
- The existing center can be shifted east along the transverse rope to accommodate a second element to its west. Maximum nominal center-to-center spacing is approximately 30 ft; actual usable spacing may be less.
- Element ends may converge toward the same north/south mechanical support points, with electrical isolation. This produces a shallow diamond-like geometry rather than two straight, parallel dipoles.
- A full-sized 80 m element might initially require approximately 15 ft of vertical droop at each end. The exact amount depends on element placement, electrical loading, and end geometry.
- Nominal 300-ohm twinlead from the feedpoints down to a ground-accessible control box. The discussed line length is about 75 ft; actual routing, length, velocity factor, and loss must be measured or specified.
- All practical switching, reactive termination, and matching hardware should be accessible from the control box rather than suspended in the trees.
- Adding coils of spare twinlead is not practical. Coax sections with baluns would add complexity and are not the preferred solution.
- QTH is wooded, with thick wet clay soil in northeastern Ohio. Use explicit ground assumptions and investigate sensitivity rather than assume perfect ground.

The earlier project source document was not accessible during the chat. The current geometry above comes directly from Dudley's subsequent description, not from a verified drawing or survey. Dimensions and conductor parameters beyond those stated are open items.

Nominal coordinate convention for the first model: x east, y north, z up; ground z = 0. Use SI units internally and accept feet where appropriate. Measure support locations and heights before refining the physical model.

### 5.2 Performance objectives

- Highest priority: useful directional improvement on **80 m**, particularly at DX elevation angles.
- Additional useful gain on **40 m and 30 m**.
- Switchable east/west directions, maintaining a reasonably broad and useful directional pattern rather than chasing a very narrow maximum front-to-back null.
- Preserve acceptable usability on other bands, recognizing the existing 100-ft doublet already exhibits higher-order patterns.
- Potential **160 m top-loaded vertical** operating mode; not a mandatory first implementation.
- Establish the existing doublet's modeled pattern and gain as the baseline.
- Evaluate realized gain including feedline, trap, and matching/termination losses where models exist, front-to-back, elevation patterns, bandwidth, and practical RF voltage/current and component requirements.
- Evaluate low-angle performance across a range (tentatively 10–30 degrees), not just maximum gain at any elevation angle. Choose CW operating frequencies and bandwidths explicitly before optimizing.
- Give 80 m appropriate priority; do not accept dramatic gains on one band accompanied by unacceptable degradation on another. Exact objective weights and minimum improvements remain to be decided.

At 75 ft, the horizontal antenna is roughly 0.27 wavelength high on 80 m, 0.54 wavelength on 40 m, and 0.77 wavelength on 30 m at representative CW frequencies. A simple horizontal dipole over ideal conducting ground has a relatively high first elevation maximum on 80 m (roughly 67 degrees), versus about 28 degrees on 40 m and 19 degrees on 30 m. These figures are illustrative references, not predictions for the proposed array over actual ground.

### 5.3 Competing physical configurations

**A — Existing doublet plus single 80 m parasitic element.**
- Move the driven doublet center east and suspend the parasitic center to the west.
- Route an independent 300-ohm line to the control box and switch its reactive termination to change its induced current.
- Converging ends and possible vertical tails resemble some close-coupled characteristics of a Moxon, but are not a conventional Moxon.
- Good low-complexity baseline; on 40 m the long parasitic wire may exhibit a center current minimum, reducing center-load control. On 30 m its higher-order modes may still respond to loading, but the pattern must be modeled.

**B — Existing doublet plus horizontal multiband parasitic fan.**
- Separate near-half-wave wires for 80/40/30 m sharing one center feedpoint and twinlead.
- Attach fan ends to suitable electrically isolated supports along the longitudinal span.
- A 30 m half-wave leg is only approximately 23 ft long; it cannot span a full 30 ft sideways. This constrains an asymmetric arrangement.

**C — Two mirror-image horizontal 80/40/30 m fan dipoles.**
- Replace the existing doublet with two symmetrical fans, centers on opposite sides of the transverse support span.
- Use a nonconductive longitudinal support rope to provide intermediate attachment points; electrically isolate all wire ends even when sharing support hardware.
- At 30 ft center separation, each fan need span only 15 ft to reach the middle longitudinal support. Illustrative full-size lengths are 132, 66, and 46 ft on 80, 40, and 30 m. Assuming a 100-ft north/south span, 80 m tails would be about 14 ft per end; 40/30 m end support separations would be about 59/35 ft. These are geometric estimates, not tuned dimensions.
- Both fan assemblies have independent balanced lines; either can be driven or parasitic. Mirror symmetry may simplify east/west reversal if the actual environment is also approximately symmetric.
- Multiple wires may interact or create complex patterns above 30 m; investigate rather than assume the unused assembly can be perfectly disabled.

**D — Two mirror-image trapped 80/40/30 m dipoles.**
- Two traps per leg (30 m inner trap, 40 m outer trap), eight traps for two dipoles.
- Below their resonances the traps act inductively, potentially allowing 80 m wire length to fit the available span without vertical tails.
- Fewer suspended wires and simpler current paths than a fan; additional trap weight, loss, voltage stress, and mechanical support burden.
- Use lightweight high-Q coils and independent strain relief if ultimately built. Earlier AirDux-style coil concepts are relevant.
- Optimize against fan and simple parasitic baselines; no configuration is selected yet.

### 5.4 Trap design starting points

Dudley's established practice is to tune traps below the operating band to reduce dissipation. W8JI's article argues against operation at trap resonance and gives examples around 7–12% below the 40 m lower edge; the article contains both 6.51 and 6.15 MHz values, with an ambiguity about whether they represent distinct cases. It does not establish a universal percentage rule.

Starting hypothesis: resonance 10% below the lower band edge; explore an initial 5–15% detuning range, subject to engineering feasibility. Another practical rule (PA0FRI/HF Kits) selects capacitance in pF approximately equal to the band designation in meters. This yields roughly constant LC impedance scale across bands.

| Trap | Initial C | Initial resonance | Ideal L |
|---|---:|---:|---:|
| 40 m | 40 pF | 6.300 MHz | 15.95 µH |
| 30 m | 30 pF | 9.090 MHz | 10.22 µH |

These are starting values, not final designs. Include effective capacitance (including coil stray capacitance and mounting), measured or plausible frequency-dependent coil Q, and correct complex impedance of finite-loss traps. The L/C ratio, trap position, wire section lengths, and detuning are optimization variables. The trap need only provide the impedance required to obtain the useful current distributions; perfect isolation is not necessary. Since a remote tuner handles matching, a 50-ohm feedpoint impedance is not the primary optimization target.

### 5.5 Electrical operating modes

- One antenna driven differentially while the other receives a selectable passive reactive termination.
- Swap driven and terminated ports to reverse the beam; also investigate changing the termination to achieve reflector/director behavior without swapping ports.
- Single-element higher-band operation with the other antenna detuned; an open at the control box is not necessarily an open at the antenna feedpoint and cannot be assumed to suppress all induced currents.
- Future: actively drive both antenna ports with controlled magnitude and phase.
- Future: connect the conductors of both twinlead lines together at the bottom and excite common-mode current against a suitable radial system, creating a top-loaded vertical for 160 m. The wires form the upper loading structure. The balanced 300-ohm differential-mode transmission-line impedance is not the common-mode impedance. Model the physical feedlines and ground system explicitly for this mode; it is not represented by the two differential ports. At 75 ft, the vertical height is about 0.14 wavelength on 160 m.

## 6. Proposed analysis and optimization architecture

### 6.1 Separate electromagnetic and external circuit calculations

Given fixed physical geometry, trap parameters, environment, and frequency, two differential antenna feedpoints can be characterized as a linear two-port:

```text
[V1]   [Z11 Z12] [I1]
[V2] = [Z21 Z22] [I2]
```

For port 1 driven and a passive load ZL on port 2, with both antenna port currents defined into the antenna:

```text
I2/I1 = -Z21 / (Z22 + ZL)
```

Use independent, linearly independent excitations to obtain the impedance matrix and complex far-field components associated with the two port currents. Make the source convention and normalization explicit. If using voltage-excitation basis simulations, recover the unit-current basis through the measured port-current matrix. Do not add field magnitudes or gains in dB; superpose complex vector fields with consistent phase, polarization, coordinates, and normalization. Calculate resulting radiated/accepted power and normalize comparisons consistently.

This allows many external component values and active excitation ratios to be evaluated without rerunning NEC for each combination. Repeat the electromagnetic calculations when frequency, antenna geometry, trap parameters, or relevant environmental conditions change.

For initial differential-mode calculations, use an external transmission-line/circuit representation. If the physical feedline radiates or couples appreciably, validate and refine the electromagnetic model. For explicitly common-mode operation, include the actual conductors and return paths in a separate full electromagnetic model.

### 6.2 Transmission-line and termination constraints

For an ideal lossless line of characteristic impedance Z0, electrical length theta, and ground-end load ZT:

```text
ZL = Z0 * (ZT + j Z0 tan(theta)) / (Z0 + j ZT tan(theta))
theta = 2 pi f length / (c * velocity_factor)
```

An ideal lossless line can transform a reactive termination into any target reactance (including appropriate open/short cases). Whether a practical low-loss termination is possible is a separate question.

Example only: 75 ft, 300 ohms, velocity factor 0.85 gives electrical lengths about 115, 228, and 327 degrees at 3.55, 7.05, and 10.12 MHz. Model measured or estimated line loss, VF, and variations due to moisture/routing. Practical load choices include switched L, C, series/parallel LC, open, and short. Include real component Q, parasitics, voltage/current and tolerance constraints. Do not assume coiling or switching extra twinlead is viable. No extra baluns or line sections unless justified by results.

At some frequencies, the target current magnitude and phase may be unattainable with a passive load even though the required reactance alone is mathematically realizable. Actively phased operation is a possible subsequent alternative.

### 6.3 Nested multiband/multistate optimization

4NEC2 provides hill-climbing/genetic optimization and frequency sweeps, but its documented sweep objective mechanisms do not conveniently express this full problem: disjoint operating bands, shared physical geometry, and independent switchable electrical states.

Proposed structure:
1. **Outer optimization:** physical geometry, shared wire lengths, trap characteristics and positions, center spacing, and other shared parameters.
2. **Electromagnetic characterization:** run the solver at required frequencies for each candidate antenna.
3. **Inner optimization:** independently optimize practical ground-end termination/switch or feed settings for each band/direction. Check across the required bandwidth, not just a single point.
4. **Aggregation:** evaluate a documented overall figure of merit prioritizing 80 m and requiring useful performance on 40/30 m. Compare with the baseline and evaluate efficiency, bandwidth, robust patterns, and hardware practicality.

Prefer robust near-optimal designs with straightforward components to fragile mathematical maxima. Begin with sweeps and simple low-dimensional cases; use more sophisticated numerical optimization when justified. Neither optimizer method nor objective weights have been selected.

## 7. Proposed initial stories and acceptance criteria

The following constitute a preliminary backlog, not authorized implementation. Refine them into independent stories with inputs, scope, expected outputs, and explicit acceptance criteria in the repository.

| ID | Story | Key acceptance evidence |
|---|---|---|
| S01 | Reproducible headless NEC execution | Run a standard reference dipole with one solver; record version, model, output, repeatability, and failures; compare Windows/Linux reference results where available. |
| S02 | Parameterized NEC model generation | Emit valid standard NEC decks from a defined geometry; check units, symmetry, tags, connections, and segmentation; inspect a generated model in 4NEC2. |
| S03 | Parse solver output | Extract complex port voltage/current/impedance, accepted power, and complex far-field components with documented conventions; test against reference outputs. |
| S04 | Validate two-port representation | Recover impedance matrix and complex field basis, verify reciprocity within documented tolerance, and match direct NEC simulations for several excitations and passive terminations. |
| S05 | External line and termination circuits | Validate limiting cases (short/open, quarter/half-wave lines, lossy line), load signs, component models, and power balance against analytical or independent numerical references. |
| S06 | Single-state termination evaluation | Match direct loaded NEC results for representative fixed geometries; generate gain, patterns, current ratios, input impedance, and loss comparisons. |
| S07 | Single-band optimization | Recover a reference optimum or demonstrate agreement with a sufficiently fine sweep; report practical components and sensitivity. |
| S08 | Multiband/multistate optimization | Share immutable geometry across states; permit per-state termination settings; prove objective, constraints, and output reproducibility on a small example. |
| S09 | Finite-Q trap modeling | Verify complex impedance across the relevant bands, modeled dissipated power, and direct NEC comparison. |
| E01 | Baseline site model | Document existing doublet model assumptions and baseline patterns on 80/40/30 m, with convergence and ground sensitivity checks. |
| E02 | Compare simple parasitic geometry | Sweep spacing, end convergence, parasitic length, and termination; quantify improvement on 80 m and explore higher bands. |
| E03 | Compare fan vs trapped alternatives | Compare practical optimized designs within identical site constraints and with consistent loss assumptions, not just idealized gain. |
| E04 | Active phased operation | Compare active excitation against passive operation using realizable feed networks and normalized power. |
| E05 | Top-loaded vertical mode | Build explicit common-mode conductors and radial model; compare low-angle 160 m performance with other available antennas if baseline data are available. |

Define tolerances and reference model details in each story before implementation. Keep numerical correctness, engineering validation, and actual field measurement separate; solver agreement alone does not prove on-air performance.

## 8. Other candidate antenna projects

Future folders might cover orthogonal 80 m half-squares, geographically separate 40/30/20 m phased arrays for NE/SW and NW/SE, top-loaded 160 m verticals, a two-wavelength 160 m loop, and separate trap optimization. These are possible applications of the common framework, not current scope commitments.

## 9. Open decisions before serious modeling

- Confirm support coordinates and heights, conductor gauge/material, actual wire lengths, center insulator position range, mechanical end separation, and whether a new central longitudinal rope is practical.
- Confirm feedline type, length/routing, velocity factor, and losses; determine control-box location.
- Define frequencies, target azimuth/elevation ranges, minimum acceptable improvement, efficiency/voltage constraints, and band weighting.
- Establish soil parameter ranges and environmental simplifications.
- Select the reference NEC implementation, establish numerical tolerances and reproducibility standards, and verify native Windows and Linux execution.
- Determine initial optimizer strategy and useful geometry/termination parameter boundaries.
- Obtain or replace the unavailable earlier source document and reconcile it with this current design brief.

## 10. References discussed

- W8JI, trap measurements and analysis: https://w8ji.com/traps.htm
- PA0FRI, LC trap design and capacitance heuristic: https://www.pa0fri.com/Ant/W3DZZ/w3dzztrap%20eng.htm
- HF Kits, trap construction and capacitance heuristic: https://www.hfkits.com/construction-manual-antenna-trap-v2/
- L. B. Cebik, W4RNL, Modeling Trap Antennas: https://www.antentop.org/w4rnl.001/trap.html
- Historical switched reactance parasitic array example, Ham Radio, October 1980: https://electronicsandbooks.com/edt/manual/Magazine/H/Ham%20Radio%20Magazine%20US/Ham%20Radio%20Magazine%201980/10%20October%201980.pdf
- 4NEC2 home and FAQ: https://www.qsl.net/4nec2/ ; https://qsl.net/4nec2/faq.htm
- 4NEC2 supplemental NEC engines: https://qsl.net/4nec2/supfiles.htm
- 4NEC2 manual (optimizer and command-line mode): https://hamwaves.stroobandt.com/antennas/doc/4nec2.rtf.pdf
- Ubuntu NEC2C package: https://packages.ubuntu.com/noble/hamradio/nec2c
- NEC2C command-line manual: https://manpages.debian.org/bookworm/nec2c/nec2c.1.en.html
- VS Code WSL development: https://code.visualstudio.com/docs/remote/wsl
- Native Windows Codex and WSL options: https://learn.chatgpt.com/docs/windows/windows-app

## 11. Instructions for the next conversation or coding agent

Treat this file as project seed context, not an implementation specification. Start by creating or reviewing the repository's governing documents and defining the first small, verifiable stories. Do not start with a large multiband optimizer. First prove the solver interface, physical model generation, and numerical correctness; then grow the shared tools through actual antenna investigations. Preserve decisions and rationale as the project evolves.
