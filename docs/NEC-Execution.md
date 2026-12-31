
# NEC Execution

## Purpose

Record established knowledge about programmatic execution of standalone NEC calculation engines, including NEC-5 and the NEC2DXS engines provided with 4NEC2.

This document records experimental findings and known limitations. It does not prescribe a software architecture or implementation.

## Installed Environment

Initial investigation: 2026-12-27.

- Operating system: Windows
- 4NEC2 version: 5.9.3
- Installation directory: `C:\4nec2`
- Executable directory: `C:\4nec2\exe`

The installation also contains example models, reference data, documentation, configuration files, and auxiliary utilities.

The executables are to be used from their existing installation locations rather than copied into the project repository.

## Preferred Calculation Engine: NEC-5

Updated 2026-12-30.

For new modeling runs, prefer the 64-bit `NEC5CL_x13.exe` command-line engine (Roy Lewallen revision dated May 7, 2022). NEC2DXS remains supported for reproducing earlier experiments and cross-validating results. Record the engine and version in each example; do not assume numerically identical results across engines.

### Installation location

- Permanent distribution directory: `C:\NEC5CL_x13`
- Executable: `C:\NEC5CL_x13\NEC5CL_x13_executable\NEC5CL_x13.exe`

The executable at this permanent location was verified to exist on 2026-12-30. If the path does not exist, report the missing installation rather than silently substituting a solver. Keep the complete NEC-5 distribution separate from `C:\4nec2`, and do not store solver binaries in the repository.

### Headless execution

Unlike NEC2DXS, NEC-5 accepts the input and output filenames as positional command-line arguments. Run from a separate job working directory containing a resolved numerical input deck. Use:

```powershell
& 'C:\NEC5CL_x13\NEC5CL_x13_executable\NEC5CL_x13.exe' model.nec result.out
```

Each job should use an independent directory; NEC-5 may generate local Sommerfeld table files (e.g., `SOMMPD.NEX`). Inspect the output for expected frequency, ground model, source impedance and completion markers; do not trust the exit code alone. NEC-5 varies in report column layout and precision relative to NEC2DXS, so parsers must account for the engine.

### Verified behavior and limitations

- On 2026-12-30, NEC2DXS failed to launch in the chat execution environment with Windows error 623 (illegal system DLL relocation). This does not establish that NEC2DXS is broken in other execution environments.
- The already-downloaded 64-bit NEC-5 executable ran successfully without installation changes. No download or modification of either solver was performed.
- Verified headless Sommerfeld-ground source-impedance calculations, including numerical decks with `PT -1`, `XQ`, and distributed series inductance (`LD 2`).
- The 66 ft reference dipole at 75 ft, 7.05 MHz, 41 segments, gave 58.10 - j53.14 ohms with NEC-5 versus 57.8923 - j49.9235 ohms with NEC2DXS. This is a useful cross-check, not proof of identical numerical behavior.
- See [100 ft doublet with 75 ft twinlead](../examples/doublet-100ft-twinlead/README.md) for the NEC-5 multiband impedance and external lossy-line calculation example. Its experimental script uses the permanent executable path above.
- NEC-5 x13 produced 41 wire-current rows on the reference dipole and reported its feedpoint impedance as 58.100 − j53.136 Ω at 7.05 MHz. Two concurrent jobs in separate directories produced a 4-sample selected-angle pattern and a 32,760-sample full pattern.
- At theta 60° and phi 0°, both jobs reported 7.64 dBi. The selected calculation at 100 m reported an E(phi) magnitude of 0.0127724 V/m at −87.31°, consistent with the full calculation's zero-range convention after applying the printed propagation factor.
- An FR sweep calculated 7.05 and 7.15 MHz with four pattern samples at each frequency. A second RP card added one sample at 7.15 MHz. NEC2DXS Build 2.7 also launched successfully in this session and reproduced the reference dipole impedance.
- The [NEC Python tools](NEC-Tools.md) document the verified formats and include reproducible live tests. Solver capacity, performance across models, and specialized NEC outputs remain open.

## Available NEC2DXS Calculation Engines

The following 32-bit Windows console executables were successfully executed independently of the 4NEC2 graphical application.

| Executable | Reported segment capacity |
| --- | ---: |
| nec2dxs500.exe | 500 |
| nec2dxs1K5.exe | 1,500 |
| nec2dxs3k0.exe | 3,000 |
| nec2dxs5k0.exe | 5,000 |
| nec2dxs8k0.exe | 8,000 |
| nec2dxs11k.exe | 11,000 |

All six report Build 2.7 and produced identical numerical results for the small reference model used during the investigation.

The reported segment capacities have not been independently verified.

The following legacy executables could not be launched on the current Windows system:

- nec2d.exe
- nec2d512.exe
- nec2d960.exe
- nec2d1k4.exe
- Somnec2d.exe

Windows reported these as invalid applications for the platform.

No NEC-4 calculation executable was found.

## NEC2DXS Direct Headless Execution

The NEC2DXS engines can be executed directly without launching 4NEC2.

The engine receives two lines through standard input:

1. Input model filename.
2. Output report filename.

The following example was verified using the Windows command interpreter from a working directory containing `model.nec`:

    (echo model.nec&echo result.out)> filenames.txt
    "C:\4nec2\exe\nec2dxs500.exe" < filenames.txt > console.txt

The numerical calculation results are written to `result.out`.

The executable banner, prompts, and console diagnostics are captured in `console.txt`.

Passing input and output filenames as positional command-line arguments did not produce a report during testing.

The `-h` argument did not display command-line help.

## Working Directory and Dependencies

The executable can be launched from its installation location while using an independent directory as its process working directory.

Relative input and output filenames are resolved relative to that working directory.

Free-space and Sommerfeld-ground simulations were successfully executed in temporary job directories without additional local configuration or ground data files.

These simulations also succeeded with a process environment containing only `SystemRoot`.

Separate working directories allow independent simulations to use identical input and output filenames without interference.

## NEC2DXS Filename Limitations

Spaces in relative filenames and short absolute paths worked during testing.

Tested ASCII filename and path strings of 80 characters worked. Strings of 81 characters were truncated.

Short relative filenames within independent working directories are therefore preferable.

Unicode filename support has not been investigated.

## Input Model Requirements

The calculation engines accept resolved numerical NEC input decks.

An example model containing 4NEC2 symbolic expressions failed when submitted directly to the engine.

A numerical model adapted from that example executed successfully.

Model generation must therefore either produce resolved numerical NEC decks or employ an appropriate preprocessing mechanism.

No particular model generation or preprocessing strategy has yet been selected.

## Output Data

The numerical output is a text report.

The tested reports contained:

- Complex feedpoint voltage.
- Complex feedpoint current.
- Complex feedpoint impedance.
- Power budget information.
- Far-field magnitudes and phases requested through RP cards.

These results provide a basis for subsequent investigations into automated result extraction, radiation pattern analysis, and external circuit modeling.

See [NEC Python tools](NEC-Tools.md) for the verified report conventions and normalization.


## Selective Output Generation

Subsequent experiments demonstrated that the NEC2DXS engines can execute models without generating radiation pattern output.

The following output configurations were tested:

- `RP`: Calculate and report the requested radiation pattern.
- `XQ`: Execute the model without requesting a radiation pattern.
- `XQ` with `PT -1`: Execute the model with the segment current listing suppressed.

The choice of output configuration had no effect on the calculated feedpoint impedance in the tested cases.

### Performance Measurements

Five interleaved runs of each configuration were performed using the original 66 ft reference dipole at 7.05 MHz.

| Output configuration | Report size (bytes) | Median process time |
| --- | ---: | ---: |
| Full one-degree radiation pattern (RP) | 4,010,183 | 2.12 s |
| Execution without pattern (XQ) | 13,010 | 0.131 s |
| XQ with current listing suppressed (PT -1) | 8,930 | 0.128 s |

All three configurations produced the same feedpoint impedance:

    57.8923 - j49.9235 ohms

Full-pattern calculations also reproduced the impedance values obtained from compact calculations at the optimized dipole lengths.

Omitting radiation pattern generation reduced median process time by approximately a factor of 16.

Suppressing the segment current listing provided little additional execution time improvement but further reduced report size.

The smallest report was approximately 449 times smaller than the full radiation pattern report.

These measurements are specific to the reference antenna, requested pattern resolution, solver, and local execution environment.

### Implications

NEC output requests can be adapted to the numerical quantities required by a particular investigation.

For impedance-based calculations, radiation pattern generation is unnecessary.

For radiation-based calculations, the requested angular coverage and resolution may potentially be limited to the quantities required by the investigation.

The performance benefit of reduced angular sampling has not yet been experimentally quantified.

Detailed radiation patterns and current distributions remain available when required for final evaluation, verification, or engineering analysis.

### Experimental Evidence

The selective-output investigation was performed as part of the dipole resonance optimization experiment.

See:

- [Dipole resonance reference case](../examples/dipole-resonance/README.md)
- [NEC Optimization](NEC-Optimization.md)

The preserved experiment includes the benchmark data, numerical results, and associated calculation artifacts.


## Ground Modeling

Both free-space simulations and GN 2 Sommerfeld-ground frequency sweeps were successfully executed directly.

The tested Sommerfeld-ground models did not require a separate invocation of Somnec2d.exe or additional job-local ground calculation files.

The full range of supported ground configurations has not been investigated.

## Failure Detection

Process exit codes cannot be relied upon as the sole indicator of successful execution.

Observed behavior:

| Condition | Result |
| --- | --- |
| Missing input file | Exit code 0, console diagnostic, no report |
| Invalid NEC card | Exit code 0, partial report containing `FAULTY DATA CARD LABEL` |
| Existing output file | Output file overwritten |

A reliable determination of simulation success will therefore require examination of the generated report and relevant diagnostics.

The existence of an output file alone does not establish that a simulation completed successfully.

A fresh output path is preferable to avoid mistaking stale results for current results.

Detailed failure detection remains a subject for subsequent investigation.

## Concurrent Execution

Four overlapping processes were tested using `nec2dxs500.exe`.

Each process performed a 12-frequency Sommerfeld-ground sweep.

Each simulation used a separate working directory with identical input and output basenames.

All 48 frequency results were produced successfully.

Each concurrent report matched its corresponding serial reference report after timing lines were excluded.

This establishes that independent solver processes can execute concurrently under the tested conditions.

The following have not yet been established:

- Maximum practical concurrency.
- Memory consumption at large segment counts.
- Parallel execution throughput.
- Behavior with shared working directories.
- Optimal selection among the available engines.

## 4NEC2 Front-End Execution

The installed documentation describes a noninteractive invocation of the 4NEC2 application:

    4nec2.exe model.nec -I

The option is documented with a capital letter I.

The application can preprocess symbolic NEC models and invoke the calculation engine.

It also manages intermediate and output files.

This mode has not yet been experimentally verified because the documentation describes writes to the installation's output directory.

Direct calculation engine execution does not require the 4NEC2 front end.

4NEC2 remains available for interactive model inspection, visualization, and reference calculations.

## Installed Reference Documentation

Relevant files include:

- `C:\4nec2\exe\4Nec2.rtf`
- `C:\4nec2\exe\4nec2.bat`
- `C:\4nec2\_GetStarted.txt`
- `C:\4nec2\Cards.rtf`

The installed batch launcher provides additional evidence of the two-filename standard input invocation mechanism.

The installation also contains CHM and legacy HLP documentation.

## Outstanding Questions

Future investigations may include:

- Comparison with reference calculations performed through 4NEC2.
- Execution of representative loaded and multiband HF antenna models.
- Numerical output parsing and validation.
- Engine capacity and performance characterization.
- Additional failure conditions and incomplete frequency sweeps.
- Reproducibility across executable versions and machines.
- Symbolic model preprocessing, if needed.

## Provenance

The NEC2DXS findings in this document originate from the initial Codex technology discovery investigation performed on the local Windows computer on 2026-12-27. NEC-5 findings were added from the 2026-12-30 doublet experiment.

Experimentally verified behavior is distinguished from installed documentation and untested capabilities.

Neither the 4NEC2 installation nor the project repository was modified during that investigation.

Temporary experimental scripts, models, and reports were retained in a local scratch directory but have not been incorporated into the repository.

No production software architecture or implementation has been selected as a result of this investigation.
