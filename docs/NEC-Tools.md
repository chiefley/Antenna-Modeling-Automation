# NEC Python tools

Use Python 3.10 or later from the repository root. The tools use the standard library. See [NEC Execution](NEC-Execution.md) for installation and solver history.

## Run a deck

```python
from src.nec import run

job = run(
    "examples/reference-dipole/reference/reference.nec",
    job_root="scratch/nec-jobs",
    timeout=60,
    expected_frequencies_mhz=[7.05],
)
print(job.engine, job.version, job.elapsed_seconds, job.directory)
print(job.report.calculations[0].sources[0].impedance_ohm)
```

Supply a path to a resolved numerical NEC input file. Each call copies the file unchanged into a new directory beneath the required `job_root`. Decks that need additional local input files require separate setup and have not been verified with this runner.

| `engine` | Default executable | Invocation |
| --- | --- | --- |
| `"nec5"` (default) | `C:\NEC5CL_x13\NEC5CL_x13_executable\NEC5CL_x13.exe` | Deck and report names as command-line arguments |
| `"nec2dxs"` | `C:\4nec2\exe\nec2dxs500.exe` | Deck and report names on separate lines via standard input |

Pass `executable=Path(...)` to override either default. The runner uses the requested engine exclusively. `timeout` limits solver process execution in seconds and defaults to 60.

Jobs can run concurrently with the same `job_root`. Each directory retains `model.nec`, `console.txt` (combined stdout and stderr), `result.out` if produced, `job.json`, and any solver-generated files. The metadata includes executable path, engine, banner version when available, elapsed process time, exit code and error details. The caller manages retention. A new directory is used even for a retry.

A missing executable, failed launch, timeout, nonzero exit code, solver failure diagnostic, or rejected report raises `ExecutionError`. Its `job_dir` identifies the artifacts when a directory was created. An unreadable input deck or unwritable job root can raise the underlying filesystem exception. Use `job.report.solver_seconds` for the engine-reported runtime and `job.elapsed_seconds` for measured process time.

## Extract an archived report

```python
from src.nec import parse_report

report = parse_report("examples/reference-dipole/reference/reference.out")
for result in report.calculations:
    for source in result.sources:
        print(result.frequency_mhz, source.tag, source.segment, source.impedance_ohm)
    for pattern in result.patterns:
        print(pattern.range_m, len(pattern.samples))
```

`parse_report(path, expected_frequencies_mhz=None)` reads the numerical text report without a solver. It detects the report format and returns an ordered list of calculation blocks. Repeated frequencies can represent separate calculations. Pass an ordered list of expected frequencies to check its length and values. Missing files and invalid or incomplete reports raise `ReportError`.

| Result | Fields and conventions |
| --- | --- |
| Calculation | `frequency_mhz`, `sources`, `currents`, `power`, `patterns` |
| Source | Printed tag and solver segment number, complex peak voltage (V) and current (A), impedance (ohms), admittance (S), and accepted power (W). NEC-5's printed element type is available as `element_type`. NEC2DXS leaves it unset. |
| Wire current | Printed global segment number and tag, center coordinates and segment length in solver-normalized wavelengths, complex peak current in A. NEC-5 reports normalization by 2π/abs(k) in its table header. |
| Power | `input_power`, `radiated_power`, and reported loss terms such as `wire_loss`, `structure_loss`, `surface_loss`, and `network_loss` in W. `efficiency` is the solver's power-budget efficiency in percent. Keys follow the terms printed by the engine. |
| Pattern | Samples in report order, `range_m` when explicitly reported, gain kind and basis as printed, and `average_gain_linear` if requested and printed. |
| Pattern sample | `theta_deg` is measured from +Z, so elevation is 90° − theta. `phi_deg` runs from +X toward +Y. `gain_db` is the ordered pair of component gains followed by total gain. Components use vertical/horizontal or major/minor as indicated by `gain_basis`. Power gain is relative to an isotropic radiator at the same accepted power (dBi). Directive gain uses radiated power as the reference. Solver floor values such as −999.99 dB are preserved. |
| Polarization and field | `axial_ratio` is the minor-to-major field ratio, `tilt_deg` and `sense` use the printed NEC conventions, and `e_theta` and `e_phi` are reconstructed as magnitude times exp(j × phase). With an explicit range the samples are in V/m. At zero requested range, retain the reported far-field coefficients with the exp(−jkR)/R factor omitted. |

The source-power check uses Re(V × conj(I))/2 with peak phasors. Power-budget efficiency is the printed radiated-to-accepted power ratio. Upper-hemisphere power requires an angular integration with the appropriate normalization. Total system efficiency also depends on feedline and matching losses outside the deck.

## Validation and format coverage

The parser requires a recognized report header, an echoed EN card, final RUN TIME, and numerical results. For the verified voltage-fed wire workflow it checks echoed FR mode 0 and 1 requests, XQ and RP mode 0 calculations, source row counts, full wire-current listings, and each ordinary RP angular grid at its printed 0.01° resolution. An average-only RP request can legitimately contain zero samples and is checked for its average gain. Missing expected data raises an error. Suppressed PT output and absent RP output normally yield empty lists. Impedance and power checks use up to 0.05% relative tolerance to accommodate printed precision, with absolute allowances for small powers and efficiency in percentage points. The frequency comparison allows 0.005% for report rounding.

Verified report families are the 64-bit NEC-5 x13 and NEC2DXS Build 2.7 layouts used in the repository. NEC-5 verification covers standard wire voltage feeds, wire currents, selected and full RP mode 0, complex fields at explicit range and at the zero-range default, and multifrequency RP. Following a sweep, an immediately repeated RP card produced an additional pattern at the last frequency on both engines.

Surface-patch currents, near-field tables, ground-wave and special RP modes, oblique incidence, and specialized excitation/receiving outputs are outside the verified formats. Selective current subsets are parsed when printed. Their complete membership is unverified. Complex card sequences may need explicit frequency expectations. The parser does not validate arbitrary NEC card semantics or the physical suitability of geometry and ground models.

## Run the tests

```powershell
python -B -m unittest discover -s tests -p test_nec_reports.py -v

$env:NEC_LIVE = "1"
python -B -m unittest discover -s tests -p test_nec_live.py -v
Remove-Item Env:NEC_LIVE
```

Archived tests use the original example reports. Live tests use the configured default installations and isolated temporary directories. They submit selected and full grids concurrently, check a two-frequency sweep, compare the finite-range field against the zero-range field times the propagation factor, exercise NEC2DXS stdin, and verify timeout and invalid-deck handling.
