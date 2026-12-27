# Dipole resonance

This discovery case finds the total wire length that gives zero feedpoint reactance at 7.05 MHz. It compares a parameter sweep, bounded golden-section minimization of absolute reactance, and bisection of signed reactance. It also measures segmentation sensitivity and the cost of requesting a full radiation pattern during the search.

## Model and solver

The [reference dipole](../reference-dipole/README.md) is a horizontal, center-fed, perfectly conducting wire oriented north–south, 75 ft (22.86 m) above Sommerfeld ground. The wire diameter is 2 mm, relative permittivity is 13, and conductivity is 0.005 S/m. Total wire length is the only physical variable. Decks use meters, with x east, y north, and z up. A 1 V peak source excites the center segment of the 41- or 81-segment wire.

The experiment used the installed `C:\4nec2\exe\nec2dxs500.exe`, which reported Build 2.7 (30-Jan-2008). The scripts send each model and report filename on standard input. See [NEC Execution](../../docs/NEC-Execution.md) for the invocation and report conventions.

## Expected results

The 31-point sweep from 60 to 75 ft at 0.5 ft intervals found increasing reactance, with a single sign change from −3.16819 Ω at 68.0 ft to +8.55554 Ω at 68.5 ft.

| Method | Segments | Best evaluated length | Feedpoint impedance | NEC evaluations |
| --- | ---: | ---: | ---: | ---: |
| Sweep | 41 | 68.00000 ft | 63.2565 − j3.16819 Ω | 31 |
| Golden-section minimization | 41 | 68.13525 ft | 63.6360 + j0.00145 Ω | 15 |
| Bisection | 41 | 68.13477 ft | 63.6346 − j0.01008 Ω | 9 |
| Bisection | 81 | 68.12793 ft | 63.6380 − j0.00374 Ω | 11 |

The 41-segment searches reuse the sweep bracket. The 81-segment count includes two fresh bracket evaluations. Both iterative methods use a 0.001 ft stopping interval. At the 41-segment bisection length, 81 segments gave +0.156479 Ω of reactance. Retuning with 81 segments shortened the sampled resonant length by about 0.00684 ft. The search tolerance describes numerical convergence for a fixed deck discretization.

The tuned pattern peaked at 7.93 dBi versus 7.90 dBi for the 66 ft reference. Both peaks were east and west at 26° elevation on a 1° grid. The patterns report total gain relative to accepted feedpoint power.

At 66 ft, full-pattern, `XQ`, and `PT -1` plus `XQ` runs all returned 57.8923 − j49.9235 Ω. The original median solver times were about 2.12 s, 0.131 s, and 0.128 s, respectively, across five runs per mode. Report sizes were 4,010,183, 13,010, and 8,930 bytes.

## Reproduce on Windows

The run uses Python’s standard library and the installed engine at the path above. The plot script uses Windows PowerShell and .NET Framework charting. From the repository root, copy the three scripts to a fresh temporary directory. They write beside themselves and expect new case directories. `reference_experiment.py` is imported by the driver.

```powershell
$caseSource = (Resolve-Path -LiteralPath 'examples/dipole-resonance').Path
$rerunDir = Join-Path ([IO.Path]::GetTempPath()) ('nec-resonance-rerun-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $rerunDir | Out-Null
foreach ($scriptName in 'resonance_experiment.py', 'reference_experiment.py', 'plot_results.ps1') {
    Copy-Item -LiteralPath (Join-Path $caseSource $scriptName) -Destination $rerunDir
}
python -B (Join-Path $rerunDir 'resonance_experiment.py')
if ($LASTEXITCODE -ne 0) { throw 'Resonance experiment failed' }
& (Join-Path $rerunDir 'plot_results.ps1')
```

Compare the rerun’s numerical fields against the original JSON and CSV files. The `wall_s`, `solver_s`, and `median_solver_s` values are measurements that vary by run. Matrix `FILL`/`FACTOR` and `RUN TIME` lines may vary in raw reports. PNG rendering can depend on the Windows charting environment.

## Retained artifacts

| Artifact | Purpose |
| --- | --- |
| `resonance_experiment.py`, `reference_experiment.py`, `plot_results.ps1` | Original search and verification driver, helper module, and plot script. |
| `summary.json`, `sweep.csv`, `golden41.csv`, `bisection41.csv`, `bisection81.csv`, `output_benchmark.csv` | Original summary, ordered candidate evaluations, and benchmark measurements. |
| `sweep/`, `golden41/`, `bisection41/`, `bisection81/` | Decks, raw reports, and console logs for each sweep or search evaluation. |
| `resonant41_rechecked81/`, `benchmark/` | Raw evidence for the fixed-length segmentation check and the three output modes. |
| `patterns/` | Decks, reports, logs, and full gain grids for the original and tuned wires. |
| [Impedance plot](impedance_sweep.png), [elevation plot](elevation.png), [azimuth plot](azimuth_at_20.png) | Sweep and pattern comparisons, with cut data in `elevation.csv` and `azimuth_at_20.csv`. |

## Verification scope

All 272 archived artifacts matched the final discovery run byte for byte. A fresh rerun reproduced 198 files byte for byte, including the plots. The other 74 files differed only in timing fields or report timing lines. The original numerical results and timing measurements are preserved here.

The regenerated 66 ft baseline agreed with all 32,760 total-gain samples from the preserved reference. Full-output runs also reproduced the compact-output impedance at both tuned lengths. The earlier human-reported 4nec2 impedance check applies to the 50 ft-high reference variant. The resonance search used NEC2DXS headlessly. Independent solver validation, further segmentation refinement, and physical antenna measurements remain open.
