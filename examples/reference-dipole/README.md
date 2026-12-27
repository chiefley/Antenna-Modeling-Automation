# Reference dipole

This discovery experiment generates a resolved NEC deck from physical dimensions, runs NEC2DXS directly, and extracts feedpoint impedance, a power budget, and radiation patterns. It provides a reusable numerical reference for a simple center-fed wire over finite ground.

## Model and solver

The dipole is 66 ft (20.1168 m) long, 2 mm in diameter, perfectly conducting, and oriented north–south. The reference height is 75 ft (22.86 m). The variant changes only height to 50 ft (15.24 m). Both operate at 7.05 MHz over Sommerfeld ground with relative permittivity 13 and conductivity 0.005 S/m.

The decks use meters with x east, y north, z up, and ground at z = 0. The main cases use 41 equal segments and a 1 V peak source on the center segment (wire tag 1, segment 21). The 21- and 81-segment runs use the same centered excitation. NEC theta is measured down from zenith and phi increases from east through north. The broadside elevation cuts use phi = 0° and 180°. The 20° elevation azimuth cut uses theta = 70°.

The scripts call the installed `C:\4nec2\exe\nec2dxs500.exe` and, for the second executable check, `nec2dxs1K5.exe`. Both reported Build 2.7, dated 30-Jan-2008, with the 4nec2 5.9.3 installation. The filenames are passed on standard input from each case directory. See [NEC Execution](../../docs/NEC-Execution.md) for the established execution behavior.

## Expected results

| Quantity | 75 ft reference | 50 ft variant |
| --- | ---: | ---: |
| Feedpoint impedance | 57.8923 − j49.9235 Ω | 79.1755 − j48.9091 Ω |
| NEC input power and power-budget radiated power, each | 4.9532 mW | 4.5709 mW |
| NEC structure loss and network loss, each | 0 mW | 0 mW |
| NEC power-budget efficiency | 100.00% | 100.00% |
| Upward space-wave power, fraction of accepted power | 75.86% | 80.36% |
| Peak total gain, east and west | 7.90 dBi at 26° elevation | 6.20 dBi at 39° elevation |
| Broadside total gain at 20° elevation | 7.43 dBi | 3.88 dBi |

The space-wave patterns use accepted-power gain and a 1° grid. The budget’s 100% follows from zero structure and network losses. Soil absorption is absent from that budget. The upward space-wave fraction comes from integrating the gain grid and agrees with NEC’s built-in averaging over the upper hemisphere. Feedline, matching, and mismatch losses are outside the model.

## Reproduce on Windows

The scripts use Python’s standard library and the installed engines at the paths above. Run these PowerShell commands from the repository root. Both scripts write beside themselves and expect fresh case directories, so copy just the scripts to a new temporary directory before running them.

```powershell
$caseSource = (Resolve-Path -LiteralPath 'examples/reference-dipole').Path
$rerunDir = Join-Path ([IO.Path]::GetTempPath()) ('nec-dipole-rerun-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $rerunDir | Out-Null
foreach ($scriptName in 'dipole_experiment.py', 'check_average_gain.py') {
    Copy-Item -LiteralPath (Join-Path $caseSource $scriptName) -Destination $rerunDir
}
python (Join-Path $rerunDir 'dipole_experiment.py')
if ($LASTEXITCODE -ne 0) { throw 'Dipole experiment failed' }
python (Join-Path $rerunDir 'check_average_gain.py')
if ($LASTEXITCODE -ne 0) { throw 'Average-gain check failed' }
```

Compare the regenerated `summary.json` and CSVs with the preserved files. For raw reports, ignore matrix `FILL`/`FACTOR` timing and `RUN TIME` lines. A rerun also generates the three `reference_xs1500/` CSVs, whose original contents were byte-identical to the corresponding `reference/` CSVs.

## Retained artifacts

| Artifact | Purpose |
| --- | --- |
| `dipole_experiment.py` | Generates decks, runs the main and check cases, and extracts numerical results. |
| `check_average_gain.py` | Verifies the integrated space-wave power fraction with NEC’s built-in averaging. Run after the main script. |
| `summary.json` | Original numerical summary, including convergence results and pattern samples. |
| `reference/`, `lower_height/` | Original decks, raw reports, console logs, full pattern grids, and elevation and azimuth cuts. |
| `segments21/`, `segments81/` | Original decks, reports, logs, and pattern CSVs for the segmentation check. |
| `reference_xs1500/` | Original deck, raw report, and console log for the second NEC2DXS executable. |
| `reference_average/`, `lower_height_average/` | Original averaging decks, reports, and console logs. |

## Verification scope

The 41- and 81-segment reference impedances differ by about 0.22 Ω, with identical displayed peak gain and at most 0.01 dB difference across samples where the reference gain is at least −40 dBi. The two NEC2DXS executables returned the same impedance, power budget, and sampled pattern for the 41-segment reference deck.

**Human-reported 4nec2 verification.** A subsequent manual 4nec2 calculation of the 50 ft model gave exactly the same reported feedpoint impedance as the headless run, whose preserved report gives 79.1755 − j48.9091 Ω. The repository contains the headless report. The scope of the reported GUI comparison is feedpoint impedance, and independent validation with a different NEC implementation remains open. The case uses idealized geometry and ground parameters and has no field-measurement comparison.
