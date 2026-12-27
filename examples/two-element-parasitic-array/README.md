# Two-element parasitic array

This discovery case varies a lossless series reactance on a parasitic dipole to maximize eastward or westward accepted-power gain at 20° elevation. It preserves the model generation, sweep, scalar refinement, and verification runs, including the effect of selective radiation output on solver cost.

## Model and solver

Two straight 68.128 ft PEC dipoles with 2 mm wire diameter run north–south at a height of 75 ft. Their centers are 30 ft apart, with the driven dipole at x = +15 ft and the parasitic at x = −15 ft. Deck coordinates are in meters, with x east, y north, and z up. Frequency is 7.05 MHz over Sommerfeld ground with relative permittivity 13 and conductivity 0.005 S/m.

A 1 V peak source excites the driven center segment. The parasitic load uses NEC `LD 4` with zero resistance, positive reactance for inductance, and negative reactance for capacitance. Checks at ±100 Ω matched ideal series L and C encoded with `LD 0`. Both wires are oriented from south to north, and the relative phase is the argument of parasitic current divided by driven current. At 20° elevation NEC theta is 70°, with phi = 0° east and phi = 180° west.

The experiment used the installed `C:\4nec2\exe\nec2dxs500.exe`, which reported Build 2.7 (30-Jan-2008). Each deck and report filename is passed to the executable on standard input. See [NEC Execution](../../docs/NEC-Execution.md) for the invocation and output conventions.

## Expected results

| 81-segment configuration | Load | East / west gain at 20° | Driven impedance |
| --- | ---: | ---: | ---: |
| Single dipole | Western wire absent | 7.46 / 7.46 dBi | 63.64 − j0.00 Ω |
| Unloaded array | 0 Ω | 11.36 / 3.56 dBi | 54.98 + j34.69 Ω |
| Open-center array | 10 mm physical gap | 7.34 / 7.63 dBi | 62.71 − j0.29 Ω |
| Eastward optimum | +0.82 Ω, ideal 18.5 nH | 11.36 / 3.38 dBi | 55.44 + j34.79 Ω |
| Westward optimum | −80.60 Ω, ideal 280 pF | 7.81 / 9.92 dBi | 42.93 + j9.19 Ω |

Each 101-point sweep ran from −500 to +500 Ω in 10 Ω steps. Golden-section refinement used 13 additional evaluations per direction at each segmentation. The 41-segment optima were +1.23 Ω and −80.05 Ω. The 81-segment refinement shifted the loads by about 0.41 Ω and 0.55 Ω, with unchanged favored gains at the reported precision. The continuous unloaded array also reaches 11.36 dBi eastward. The westward optimum improves gain by 2.46 dB over the single dipole, with a 2.11 dB west-over-east advantage.

The two-angle request, `RP 0 1 2 1000 70 0 0 180`, agreed with the corresponding full-grid target gains, input impedance, and center currents. Across five interleaved runs per output mode, median process time was 0.198 s for two angles and 4.88 s for the full grid. The original reports were 22,199 and 4,018,675 bytes, respectively.

## Reproduce on Windows

The driver uses Python’s standard library and the engine at the path above. The plotting script uses Windows PowerShell and .NET Framework charting. Run these commands from the repository root. The scripts write beside themselves and expect fresh case directories.

```powershell
$caseSource = (Resolve-Path -LiteralPath 'examples/two-element-parasitic-array').Path
$rerunDir = Join-Path ([IO.Path]::GetTempPath()) ('nec-parasitic-array-rerun-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $rerunDir | Out-Null
foreach ($name in 'array_experiment.py', 'plot_results.ps1') {
    Copy-Item -LiteralPath (Join-Path $caseSource $name) -Destination $rerunDir
}
python -B (Join-Path $rerunDir 'array_experiment.py')
if ($LASTEXITCODE -ne 0) { throw 'Parasitic array experiment failed' }
& (Join-Path $rerunDir 'plot_results.ps1')
```

Compare the numerical fields in the regenerated CSV and JSON files. The timing fields `solver_s`, `wall_s`, and `median_solver_s` vary by run, as do matrix `FILL`/`FACTOR` timing and `RUN TIME` lines in the raw reports. PNG rendering can depend on the Windows charting environment.

## Retained artifacts

| Artifact | Purpose |
| --- | --- |
| `array_experiment.py`, `plot_results.ps1` | Original model generation, search, verification, and plotting scripts. |
| `summary.json`, `sweep*.csv`, `opt_*.csv` | Original numerical results, sweep samples, and candidate traces. |
| `baseline_selective/`, `sweep41/`, `sweep81/`, `opt_*/` | Per-run decks, raw reports, and console logs for baseline, sweep, and refinement runs. |
| `checks/` | Equivalent L/C loads, open-gap and high-reactance checks, and re-evaluation of the 41-segment optima at 81 segments. |
| `patterns/` | Full one-degree gain grids and raw runs for baseline, tuned, and mirrored arrays. Includes the [east optimum deck](patterns/81_east/model.nec) and [west optimum deck](patterns/81_west/model.nec). |
| `benchmark/`, `output_benchmark.csv` | Raw and tabulated full-versus-selective output benchmark. |
| [Gain and impedance sweep](sweep_gain_impedance.png), [current and phase sweep](sweep_currents.png) | 41-segment sweep plots. |
| [East elevation](elevation_east.png), [west elevation](elevation_west.png), [20° azimuth](azimuth_at_20.png) | 81-segment pattern cuts. The corresponding CSVs and `low_angles_81.csv` preserve the gain values. |

## Verification scope

All 912 archived artifacts matched the final discovery run byte for byte. A separate rerun reproduced 616 files exactly, including the five plots. The remaining 296 files differed only in timing lines or timing fields. The archived numerical results and original timing measurements are preserved here.

Interchanging the driven and parasitic sides reproduced the input impedances and mirrored all 32,760 reported gain samples for each optimum. The open-wire baseline retains both parasitic arms, which can carry induced current. At 41 segments the tested 5–20 mm gaps agreed to the target gains’ reported precision, and ±100 kΩ continuous-wire terminations agreed with the split-wire model within 0.02 dB at the target angles.

The search is limited to the investigated load interval, one frequency, and the specified ideal geometry. Component loss, feedlines, matching, and detailed gap parasitics are outside the model. The decks ran headlessly. Interactive 4NEC2 inspection, further segmentation refinement, independent solver validation, and physical measurements remain open.
